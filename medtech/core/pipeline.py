"""The shared pipeline. Country-neutral: everything specific comes from the country config and the scraper.

    list items -> new or changed? -> download -> really the expected file type? -> SHA-256 -> save (atomic)
    -> page text -> number, dates, draft status -> database

Safety rules:
- Each item is processed and committed on its own; one failing item never stops the others.
- The listing row is committed before the download, so a crash leaves it 'pending' and the next run retries it.
  Failed downloads stay 'failed' and are retried on every later run.
- A captcha/login page (SourceBlocked) stops the source at once; remaining items are left for a later run.
- Nothing is deleted. A changed file at the same URL becomes a second file on the same document.
- Number and date come from the file text. If the listing says otherwise, both are kept and the document is
  marked needs_review. Unknown values stay NULL.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from medtech.core.extract import FactExtractor, Facts
from medtech.core.http import SourceBlocked
from medtech.core.numbers import NumberMatch, NumberNormaliser
from medtech.core.storage import FileStore, is_expected_type, sniff
from medtech.core.text import extract_pdf
from medtech.db.models import (
    Country,
    Document,
    DocumentFile,
    DocumentRelation,
    File,
    FilePage,
    ScrapeRun,
    Source,
    SourceItem,
)
from medtech.sources.base import BaseSource, ListedItem

log = logging.getLogger(__name__)


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(s: str | None) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def listing_hash(item: ListedItem) -> str:
    payload = {"title": item.raw_title, "dates": item.raw_dates, "url": item.url, "raw": item.raw}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class ItemFailed(RuntimeError):
    pass


@dataclass
class RunResult:
    run_id: int
    status: str
    counts: dict = field(default_factory=dict)
    error: str | None = None


# ------------------------------------------------------------------------------------------- config -> database


def sync_country(session: Session, cfg: dict) -> Country:
    """Create/update the country and its sources from the YAML config (sources are never deleted)."""
    c = session.scalar(select(Country).where(Country.code == cfg["code"]))
    if c is None:
        c = Country(code=cfg["code"], name=cfg["name"])
        session.add(c)
    c.name, c.config_file = cfg["name"], cfg.get("_file")
    session.flush()
    for s in cfg.get("sources") or []:
        ensure_source(session, c, s)
    return c


def ensure_source(session: Session, country: Country, s: dict) -> Source:
    row = session.scalar(select(Source).where(Source.country_id == country.id, Source.key == s["key"]))
    if row is None:
        row = Source(country_id=country.id, key=s["key"])
        session.add(row)
    row.name = s.get("name", s["key"])
    row.base_url = s.get("base_url")
    row.scraper = s.get("scraper")
    row.enabled = bool(s.get("enabled", True))
    session.flush()
    return row


# ------------------------------------------------------------------------------------------------ the pipeline


class Pipeline:
    def __init__(self, sessions: sessionmaker[Session], country_cfg: dict, store: FileStore):
        self.sessions = sessions
        self.cfg = country_cfg
        self.store = store
        self.numbers = NumberNormaliser(country_cfg["number_series"])
        self.extractor = FactExtractor(country_cfg, self.numbers)

    # -- run ------------------------------------------------------------------------------------------------------
    def run_source(self, source: BaseSource, refetch: bool = False) -> RunResult:
        with self.sessions() as s:
            country = sync_country(s, self.cfg)
            src_cfg = next((x for x in self.cfg.get("sources") or [] if x["key"] == source.key), source.cfg)
            src = ensure_source(s, country, src_cfg)
            # a run left 'running' by a crash is closed as interrupted; its items are simply picked up again
            for old in s.scalars(select(ScrapeRun).where(ScrapeRun.source_id == src.id, ScrapeRun.status == "running")):
                old.status, old.finished_at = "interrupted", now()
            run = ScrapeRun(source_id=src.id, status="running")
            s.add(run)
            s.commit()
            run_id, country_id, source_id = run.id, country.id, src.id

        counts = dict(items_found=0, items_new=0, items_changed=0, items_unchanged=0, items_failed=0,
                      files_new=0, documents_new=0)
        status, error = "success", None
        try:
            for item in source.list_items():
                counts["items_found"] += 1
                try:
                    self._process(source, item, run_id, country_id, source_id, refetch, counts)
                except SourceBlocked:
                    raise
                except Exception as e:  # noqa: BLE001  one bad item must not stop the rest
                    counts["items_failed"] += 1
                    log.warning("%s: item %s failed: %s", source.key, item.source_key, e)
        except SourceBlocked as e:
            status, error = "blocked", str(e)
        except Exception as e:  # noqa: BLE001  listing itself failed
            status, error = "failed", f"{type(e).__name__}: {e}"
        if status == "success" and counts["items_failed"]:
            status = "failed" if counts["items_failed"] == counts["items_found"] else "partial"

        with self.sessions() as s:
            self.resolve_pending_relations(s, country_id)
            run = s.get(ScrapeRun, run_id)
            for k, v in counts.items():
                setattr(run, k, v)
            run.status, run.error, run.finished_at = status, error, now()
            s.commit()
        return RunResult(run_id, status, counts, error)

    # -- one item -------------------------------------------------------------------------------------------------
    def _process(self, source: BaseSource, item: ListedItem, run_id: int, country_id: int, source_id: int,
                 refetch: bool, counts: dict) -> None:
        h = listing_hash(item)
        with self.sessions() as s:
            si = s.scalar(select(SourceItem).where(SourceItem.source_id == source_id,
                                                   SourceItem.source_key == item.source_key))
            if si is None:
                si = SourceItem(source_id=source_id, source_key=item.source_key, listing_hash=h)
                s.add(si)
                self._copy_listing(si, item)
                counts["items_new"] += 1
            else:
                si.last_seen = now()
                if si.listing_hash != h:
                    self._copy_listing(si, item)
                    si.listing_hash, si.last_changed = h, now()
                    counts["items_changed"] += 1
                elif si.download_status == "ok" and not refetch:
                    si.last_run_id = run_id
                    counts["items_unchanged"] += 1
                    s.commit()
                    return
            si.last_run_id = run_id
            s.commit()  # listing state is saved before any download
            si_id = si.id

        # download outside any transaction
        try:
            data = source.fetch(item)
        except SourceBlocked:
            raise
        except Exception as e:  # noqa: BLE001
            self._fail(si_id, f"download: {type(e).__name__}: {e}")
            raise ItemFailed(str(e)) from e
        if not is_expected_type(data, item.expected_type):
            got = sniff(data)[0]
            if got == "text/html" and source.http is not None:
                source.http.check_gate_bytes(data, item.url)  # captcha/login -> SourceBlocked
            self._fail(si_id, f"expected {item.expected_type}, got {got} ({len(data)} bytes)")
            raise ItemFailed(f"unexpected file type {got}")

        mime, ext = sniff(data)
        digest, rel = self.store.save(data, ext)  # atomic; identical content is not rewritten

        with self.sessions() as s:
            si = s.get(SourceItem, si_id)
            si.download_attempts += 1
            f = s.scalar(select(File).where(File.sha256 == digest))
            if f is None:
                f = File(sha256=digest, path=rel, size_bytes=len(data), mime_type=mime, text_status="not_extracted",
                         original_name=item.original_name, source_url=item.url)
                s.add(f)
                s.flush()
                if ext == "pdf":
                    ex = extract_pdf(data)
                    f.page_count, f.text_status = ex.page_count, ex.text_status
                    for p in ex.pages:
                        s.add(FilePage(file_id=f.id, page_no=p.page_no, text=p.text, char_count=p.char_count,
                                       has_text=p.has_text, needs_ocr=p.needs_ocr))
                counts["files_new"] += 1
            text = "\n".join(s.scalars(select(FilePage.text).where(FilePage.file_id == f.id)
                                       .order_by(FilePage.page_no)))
            facts = self.extractor.facts(text) if text.strip() else Facts()

            doc, created = self._resolve_document(s, country_id, facts, item, si, f, source.cfg.get("default_doc_type"))
            if created:
                counts["documents_new"] += 1
            if s.get(DocumentFile, (doc.id, f.id)) is None:
                s.add(DocumentFile(document_id=doc.id, file_id=f.id, source_item_id=si.id))
            si.document_id, si.last_file_id = doc.id, f.id
            si.download_status, si.download_error = "ok", None
            s.flush()
            self._save_relations(s, country_id, doc, f, facts)
            s.commit()

    def _copy_listing(self, si: SourceItem, item: ListedItem) -> None:
        si.raw_title, si.raw_dates, si.url = item.raw_title, item.raw_dates or {}, item.url
        si.raw = {**(item.raw or {}), **{k: v for k, v in {
            "number_hint": item.number_hint, "notification_date_hint": item.notification_date_hint,
            "issue_date": item.issue_date, "publish_date": item.publish_date}.items() if v}}

    def _fail(self, si_id: int, msg: str) -> None:
        with self.sessions() as s:
            si = s.get(SourceItem, si_id)
            si.download_status, si.download_error = "failed", msg[:2000]
            si.download_attempts += 1
            s.commit()

    # -- documents ------------------------------------------------------------------------------------------------
    def _find(self, s: Session, country_id: int, n: NumberMatch, year: int | None) -> Document | None:
        if year is None:
            return None
        return s.scalar(select(Document).where(Document.country_id == country_id, Document.number_series == n.series,
                                               Document.number == n.number, Document.year == year))

    def _resolve_document(self, s: Session, country_id: int, facts: Facts, item: ListedItem, si: SourceItem,
                          f: File, default_doc_type: str | None = None) -> tuple[Document, bool]:
        notes: list[str] = []
        extra: dict = dict(facts.extra)
        number, year = facts.number, facts.year
        listed = self.numbers.normalise(item.number_hint) if item.number_hint else None
        if number is None and listed is not None:
            number = listed
            notes.append(f"number {listed.display} taken from the listing; not found in the file text")
        elif number and listed and (number.series, number.number) != (listed.series, listed.number):
            notes.append(f"listing number {listed.display} differs from file text {number.display}")
            extra["listing_number"] = listed.display
        hint_date = iso(item.notification_date_hint)
        if facts.notification_date and hint_date and hint_date != facts.notification_date:
            notes.append(f"listing date {hint_date} differs from file text {facts.notification_date}")
            extra["listing_notification_date"] = hint_date.isoformat()
        if number is not None and year is None:
            fallback = hint_date or iso(item.issue_date) or iso(item.publish_date)
            if fallback:
                year = fallback.year
                notes.append(f"year {year} taken from listing dates; no date found in the file text")

        doc = self._find(s, country_id, number, year) if number is not None else None
        if doc is None and si.document_id:
            prev = s.get(Document, si.document_id)
            if prev is not None and (prev.number is None or number is None):
                doc = prev
        if doc is None:
            doc = s.scalar(select(Document).join(DocumentFile, DocumentFile.document_id == Document.id)
                           .where(DocumentFile.file_id == f.id, Document.country_id == country_id))
        created = doc is None
        if created:
            doc = Document(country_id=country_id, extra={})
            s.add(doc)

        series_cfg = self.numbers.series_config(number.series) if number else None
        values = {
            "number_series": number.series if number else None,
            "number": number.number if number else None,
            "number_display": number.display if number else None,
            "number_raw": number.raw if number else None,
            "year": year,
            "notification_date": facts.notification_date or hint_date,
            "is_draft": facts.is_draft,
            "issuing_body": facts.issuing_body,
            "title": facts.title or item.raw_title,
            "effective_date": facts.effective_date,
            "comment_deadline": facts.comment_deadline,
            "doc_type": (series_cfg or {}).get("doc_type") or item.doc_type_hint or default_doc_type,
        }
        if facts.notification_date is None and hint_date:
            notes.append("notification date taken from the listing; not found in the file text")
        for k, v in values.items():
            cur = getattr(doc, k)
            if v is None:
                continue
            if cur is None:
                setattr(doc, k, v)
            elif cur != v and k not in ("title", "number_raw"):
                notes.append(f"{k}: stored {cur!r}, new file says {v!r}")
                extra.setdefault("conflicts", []).append({"field": k, "stored": str(cur), "new": str(v)})
        for k, v in (("title_raw", item.raw_title), ("issue_date", iso(item.issue_date)),
                     ("publish_date", iso(item.publish_date))):
            if getattr(doc, k) is None and v is not None:
                setattr(doc, k, v)
        if extra:
            merged = dict(doc.extra or {})
            for k, v in extra.items():
                merged[k] = (merged.get(k) or []) + v if isinstance(v, list) else v
            doc.extra = merged
        if notes:
            doc.review_status = "needs_review"
            old = [n for n in (doc.review_notes or "").split("\n") if n]
            doc.review_notes = "\n".join(dict.fromkeys(old + notes))
        s.flush()
        return doc, created

    # -- relations ------------------------------------------------------------------------------------------------
    def _save_relations(self, s: Session, country_id: int, doc: Document, f: File, facts: Facts) -> None:
        for r in facts.relations:
            if r.ref is None:
                continue
            exists = s.scalar(select(DocumentRelation).where(
                DocumentRelation.evidence_document_id == doc.id, DocumentRelation.relation_type == r.relation_type,
                DocumentRelation.ref_series == r.ref.series, DocumentRelation.ref_number == r.ref.number,
                DocumentRelation.ref_year.is_(None) if r.ref_year is None else DocumentRelation.ref_year == r.ref_year))
            if exists:
                continue
            target = self._find(s, country_id, r.ref, r.ref_year)
            rel = DocumentRelation(relation_type=r.relation_type, evidence_document_id=doc.id, evidence_file_id=f.id,
                                   ref_side=r.ref_side, ref_series=r.ref.series, ref_number=r.ref.number,
                                   ref_year=r.ref_year, ref_raw=r.ref_raw, evidence_text=r.evidence)
            if r.ref_side == "from":
                rel.from_document_id, rel.to_document_id = (target.id if target else None), doc.id
            else:
                rel.from_document_id, rel.to_document_id = doc.id, (target.id if target else None)
            s.add(rel)
        s.flush()

    def resolve_pending_relations(self, s: Session, country_id: int) -> int:
        """Fill in the cited side of relations whose document has been collected since."""
        n = 0
        pending = s.scalars(select(DocumentRelation).join(Document, Document.id == DocumentRelation.evidence_document_id)
                            .where(Document.country_id == country_id,
                                   or_((DocumentRelation.ref_side == "from") & DocumentRelation.from_document_id.is_(None),
                                       (DocumentRelation.ref_side == "to") & DocumentRelation.to_document_id.is_(None))))
        for rel in pending:
            if rel.ref_year is None:
                continue
            target = s.scalar(select(Document).where(
                Document.country_id == country_id, Document.number_series == rel.ref_series,
                Document.number == rel.ref_number, Document.year == rel.ref_year))
            if target is None:
                continue
            if rel.ref_side == "from":
                rel.from_document_id = target.id
            else:
                rel.to_document_id = target.id
            n += 1
        s.commit()
        return n
