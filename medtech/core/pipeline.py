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
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from medtech.core.checkpoints import CheckpointStore
from medtech.core.extract import FactExtractor, Facts
from medtech.core.http import SourceBlocked
from medtech.core.numbers import NumberMatch, NumberNormaliser
from medtech.core.relevance import RelevanceClassifier, stronger
from medtech.core.storage import FileStore, is_expected_type, sniff
from medtech.core.text import clean_title, extract_pdf, flatten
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
LOCK_NAMESPACE = 7311  # first key of pg_advisory_lock(namespace, source_id)
HINT_KEYS = ("number_hint", "notification_date_hint", "issue_date", "publish_date")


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


def _no_hints(item: ListedItem) -> ListedItem:
    """The same row without number/date hints (used when one file holds several notifications)."""
    from dataclasses import replace

    return replace(item, number_hint=None, notification_date_hint=None)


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
        self.relevance = RelevanceClassifier(country_cfg)
        self._extractors: dict = {}

    # -- run ------------------------------------------------------------------------------------------------------
    def run_source(self, source: BaseSource, refetch: bool = False) -> RunResult:
        with self.sessions() as s:
            country = sync_country(s, self.cfg)
            src_cfg = next((x for x in self.cfg.get("sources") or [] if x["key"] == source.key), source.cfg)
            src = ensure_source(s, country, src_cfg)
            s.commit()
            country_id, source_id = country.id, src.id

        # one run per source at a time: a session-level PostgreSQL advisory lock, held on its own connection
        lock_conn = self.sessions.kw["bind"].connect()
        if not lock_conn.execute(select(func.pg_try_advisory_lock(LOCK_NAMESPACE, source_id))).scalar():
            lock_conn.close()
            return RunResult(0, "locked", {}, f"source {source.key} is already running (advisory lock held)")
        try:
            return self._run_locked(source, refetch, country_id, source_id)
        finally:
            lock_conn.execute(select(func.pg_advisory_unlock(LOCK_NAMESPACE, source_id)))
            lock_conn.close()

    def _run_locked(self, source: BaseSource, refetch: bool, country_id: int, source_id: int) -> RunResult:
        with self.sessions() as s:
            # a run left 'running' by a crash is closed as interrupted; its items are simply picked up again
            for old in s.scalars(select(ScrapeRun).where(ScrapeRun.source_id == source_id, ScrapeRun.status == "running")):
                old.status, old.finished_at = "interrupted", now()
            run = ScrapeRun(source_id=source_id, status="running")
            s.add(run)
            s.commit()
            run_id = run.id
        source.checkpoints = CheckpointStore(self.sessions, source_id, run_id)

        counts = dict(items_found=0, items_new=0, items_changed=0, items_unchanged=0, items_failed=0,
                      files_new=0, documents_new=0, items_retried=0)
        status, error = "success", None
        seen: set[str] = set()

        def one(item: ListedItem) -> None:
            try:
                self._process(source, item, run_id, country_id, source_id, refetch, counts)
            except SourceBlocked:
                raise
            except Exception as e:  # noqa: BLE001  one bad item must not stop the rest
                counts["items_failed"] += 1
                log.warning("%s: item %s failed: %s", source.key, item.source_key, e)

        try:
            for item in source.list_items():
                counts["items_found"] += 1
                seen.add(item.source_key)
                one(item)
            # earlier failures that this run did not list again (e.g. their window was already complete)
            if source.retry_unlisted:
                for item in self._unfinished(source_id, seen):
                    counts["items_retried"] += 1
                    one(item)
        except SourceBlocked as e:
            status, error = "blocked", str(e)
        except Exception as e:  # noqa: BLE001  listing itself failed
            status, error = "failed", f"{type(e).__name__}: {e}"
        if status == "success" and counts["items_failed"]:
            total = counts["items_found"] + counts["items_retried"]
            status = "failed" if counts["items_failed"] == total else "partial"
        if status == "success" and getattr(source, "window_errors", None):
            status, error = "partial", "; ".join(source.window_errors)[:4000]

        with self.sessions() as s:
            self.resolve_pending_relations(s, country_id)
            run = s.get(ScrapeRun, run_id)
            for k, v in counts.items():
                setattr(run, k, v)
            run.status, run.error, run.finished_at = status, error, now()
            s.commit()
        return RunResult(run_id, status, counts, error)

    def _unfinished(self, source_id: int, seen: set[str]) -> list[ListedItem]:
        """Rebuild ListedItems for pending/failed rows not listed in this run, from what was stored."""
        with self.sessions() as s:
            rows = s.scalars(select(SourceItem).where(SourceItem.source_id == source_id,
                                                      SourceItem.download_status.in_(("pending", "failed")))).all()
        return [self._item_from_row(si) for si in rows if si.source_key not in seen]

    @staticmethod
    def _item_from_row(si: SourceItem) -> ListedItem:
        """Rebuild the ListedItem a stored listing row came from (same change-check hash as the original)."""
        raw = dict(si.raw or {})
        return ListedItem(
            source_key=si.source_key, url=si.url, raw_title=si.raw_title, raw_dates=si.raw_dates or {},
            raw={k: v for k, v in raw.items() if k not in HINT_KEYS and not k.startswith("_")},
            context=raw.get("_context") or {}, expected_type=raw.get("_expected_type", "pdf"),
            number_hint=raw.get("number_hint"), notification_date_hint=raw.get("notification_date_hint"),
            issue_date=raw.get("issue_date"), publish_date=raw.get("publish_date"),
            original_name=raw.get("_original_name"))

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
                else:
                    si.raw = {**(si.raw or {}), "_context": item.context}  # how to reach the row today
                    if si.download_status == "ok" and not refetch:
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
        name = item.original_name or (item.url or "").split("?")[0].rsplit("/", 1)[-1] or None
        if not is_expected_type(data, item.expected_type, name):
            got = sniff(data, name)[0]
            if got == "text/html" and source.http is not None:
                source.http.check_gate_bytes(data, item.url)  # captcha/login -> SourceBlocked
            self._fail(si_id, f"expected {item.expected_type}, got {got} ({len(data)} bytes)")
            raise ItemFailed(f"unexpected file type {got}")

        mime, ext = sniff(data, name)
        digest, rel = self.store.save(data, ext)  # atomic; identical content is not rewritten

        with self.sessions() as s:
            si = s.get(SourceItem, si_id)
            si.download_attempts += 1
            f = s.scalar(select(File).where(File.sha256 == digest))
            if f is None:
                f = File(sha256=digest, path=rel, size_bytes=len(data), mime_type=mime, text_status="not_extracted",
                         original_name=item.original_name, source_url=item.context.get("file_url") or item.url)
                s.add(f)
                s.flush()
                if ext == "pdf":
                    ex = extract_pdf(data)
                    f.page_count, f.text_status = ex.page_count, ex.text_status
                    for p in ex.pages:
                        s.add(FilePage(file_id=f.id, page_no=p.page_no, text=p.text, char_count=p.char_count,
                                       has_text=p.has_text, needs_ocr=p.needs_ocr))
                counts["files_new"] += 1
            self._ingest_file(s, country_id, source.cfg, item, si, f, counts)
            si.download_status, si.download_error = "ok", None
            s.commit()

    def _ingest_file(self, s: Session, country_id: int, source_cfg: dict, item: ListedItem, si: SourceItem,
                     f: File, counts: dict) -> list[Document]:
        """Read every notification in the file's stored text and record documents, relevance and relations."""
        text = "\n".join(s.scalars(select(FilePage.text).where(FilePage.file_id == f.id).order_by(FilePage.page_no)))
        extractor = self.extractor_for(source_cfg)
        facts_list = extractor.facts_all(text) if text.strip() else [Facts()]
        file_notes = self._file_notes(text, facts_list, source_cfg)
        docs: list[Document] = []
        for facts in facts_list:
            use_hints = len(facts_list) == 1  # listing hints describe one row; never pin them on a 2nd notice
            doc_type, draft, type_notes = self._classify_type(source_cfg, facts, item, text)
            if facts.is_draft is None and draft is not None:
                facts.is_draft = draft
            doc, created = self._resolve_document(s, country_id, facts, item if use_hints else _no_hints(item),
                                                  si, f, doc_type or source_cfg.get("default_doc_type"),
                                                  file_notes + type_notes)
            if created:
                counts["documents_new"] += 1
            self._apply_relevance(doc, facts.segment_text or text, facts.title, facts.lead_text)
            if s.get(DocumentFile, (doc.id, f.id)) is None:
                s.add(DocumentFile(document_id=doc.id, file_id=f.id, source_item_id=si.id))
            s.flush()
            self._save_relations(s, country_id, doc, f, facts)
            docs.append(doc)
        si.document_id, si.last_file_id = docs[0].id, f.id
        return docs

    # -- re-read stored files with the current rules --------------------------------------------------------------
    def reprocess(self, source_key: str) -> dict:
        """Re-run number/date/draft/relevance reading on every stored file of a source, from the stored page text
        (no download). Derived fields (review status/notes, relevance) are recomputed; values already stored are
        kept, and disagreements are flagged as usual. A document the current rules no longer find in its file is
        kept and marked needs_review. Nothing is deleted."""
        counts = dict(items=0, documents_new=0, documents_no_longer_read=0, failed=0)
        with self.sessions() as s:
            country = sync_country(s, self.cfg)
            src_cfg = next(x for x in self.cfg.get("sources") or [] if x["key"] == source_key)
            src = ensure_source(s, country, src_cfg)
            s.commit()
            ids = s.scalars(select(SourceItem.id).where(SourceItem.source_id == src.id,
                                                        SourceItem.download_status == "ok",
                                                        SourceItem.last_file_id.is_not(None))
                            .order_by(SourceItem.id)).all()
            country_id = country.id
        for si_id in ids:
            with self.sessions() as s:
                try:
                    si = s.get(SourceItem, si_id)
                    f = s.get(File, si.last_file_id)
                    item = self._item_from_row(si)
                    before = s.scalars(select(Document).join(DocumentFile).where(
                        DocumentFile.file_id == f.id, DocumentFile.source_item_id == si.id)).all()
                    for d in before:
                        d.review_status, d.review_notes = "auto", None
                        d.relevance = d.relevance_evidence = d.relevance_keywords = None
                        if d.number is None:  # everything about an unnumbered document comes from this file
                            d.notification_date = d.is_draft = d.doc_type = d.title = d.issuing_body = None
                            d.effective_date = d.comment_deadline = None
                    s.flush()
                    after = self._ingest_file(s, country_id, src_cfg, item, si, f, counts)
                    for d in before:
                        if d not in after:
                            d.review_status = "needs_review"
                            d.review_notes = "the current reading rules no longer find this document in its file"
                            counts["documents_no_longer_read"] += 1
                    s.commit()
                    counts["items"] += 1
                except Exception as e:  # noqa: BLE001
                    s.rollback()
                    counts["failed"] += 1
                    log.warning("reprocess item %s failed: %s", si_id, e)
        with self.sessions() as s:
            counts["relations_repointed"] = self.recheck_relations(s, country_id)
            self.resolve_pending_relations(s, country_id)
        return counts

    def recheck_relations(self, s: Session, country_id: int) -> int:
        """Re-resolve the cited side of every text-derived relation (number + cited date first). Fixes links made
        before the cited date was used; manual links are never touched."""
        n = 0
        rels = s.scalars(select(DocumentRelation).join(Document, Document.id == DocumentRelation.evidence_document_id)
                         .where(Document.country_id == country_id, DocumentRelation.origin == "text")).all()
        for rel in rels:
            target = self._find_ref(s, country_id, rel.ref_series, rel.ref_number, rel.ref_year, rel.ref_date)
            tid = target.id if target else None
            side = "from_document_id" if rel.ref_side == "from" else "to_document_id"
            if getattr(rel, side) != tid:
                setattr(rel, side, tid)
                n += 1
        s.commit()
        return n

    def _file_notes(self, text: str, facts_list: list[Facts], source_cfg: dict) -> list[str]:
        """Reasons to review every document read from this file."""
        notes = []
        marker = (self.extractor_for(source_cfg).cfg or {}).get("notification_marker")
        # heading words close together count once: "NOTIFICATION NOTIFICATION ..." (overprinted bold text) or
        # "NOTIFICATION <place>, the 11th October, 2019 CORRIGENDUM" (one notice, two heading words)
        seen = None
        if marker and text.strip():
            seen, last_end = 0, -10**9
            for m in re.finditer(marker, flatten(text)):
                if m.start() - last_end > 80:
                    seen += 1
                last_end = m.end()
        if len(facts_list) > 1:
            complete = seen == len(facts_list) and all(f.number and f.notification_date for f in facts_list)
            if not complete:  # every heading accounted for, each with a number and a date -> nothing to review
                notes.append("file holds %d notifications (headings seen: %s): %s" % (
                    len(facts_list), seen, ", ".join(f.number.display for f in facts_list if f.number)))
        if seen is not None and seen > len(facts_list):
            notes.append(f"file shows {seen} notification headings but {len(facts_list)} notification(s) "
                         f"were read; some may be missing")
        if source_cfg.get("expects_number") and text.strip() and any(f.number is None for f in facts_list):
            notes.append("no official number found in the file text")
        if not text.strip():
            notes.append("file has no readable text (needs OCR)")
        return notes

    def _apply_relevance(self, doc: Document, text: str, title: str | None = None, lead: str | None = None) -> None:
        r = self.relevance.classify(text, title, lead)
        if r is None:
            return
        best = stronger(doc.relevance, r.status)
        if best != doc.relevance:
            doc.relevance = best
            if best == r.status:
                doc.relevance_evidence = r.evidence or r.reason
                doc.relevance_keywords = r.keywords
                doc.extra = {**(doc.extra or {}), "relevance_reason": r.reason}

    # -- per-source reading rules and document types ---------------------------------------------------------------
    def extractor_for(self, source_cfg: dict) -> FactExtractor:
        """The country's reading rules, with the source's own `facts:` keys (if any) laid over them."""
        key = source_cfg.get("key")
        if key not in self._extractors:
            over = source_cfg.get("facts") or {}
            if over:
                cfg = {**self.cfg, "facts": {**(self.cfg.get("facts") or {}), **over}}
                self._extractors[key] = FactExtractor(cfg, self.numbers)
            else:
                self._extractors[key] = self.extractor
        return self._extractors[key]

    def _classify_type(self, source_cfg: dict, facts: Facts, item: ListedItem, text: str):
        """(doc_type, is_draft, notes) from the source's `doc_type_rules` / `draft_rules` (first match wins).
        Only for documents without an official number; numbered ones take their series' type."""
        rules = source_cfg.get("doc_type_rules")
        if not rules or facts.number is not None:
            return None, None, []
        title = clean_title(item.raw_title) or ""
        head = flatten(text)[:int(source_cfg.get("type_text_chars", 1500))]
        section = (item.raw or {}).get("section")

        def hit(rule: dict) -> bool:
            if rule.get("section") and section not in rule["section"]:
                return False
            found = [re.search(p, t) for p, t in ((rule.get("title"), title), (rule.get("text"), head)) if p]
            return (all(found) if rule.get("all") else any(found)) if found else True

        doc_type = next((r["type"] for r in rules if hit(r)), None)
        draft = True if any(hit(r) for r in source_cfg.get("draft_rules") or []) else None
        notes = [] if doc_type else ["document type unclear (no type rule matched)"]
        return doc_type or "other", draft, notes

    def _copy_listing(self, si: SourceItem, item: ListedItem) -> None:
        si.raw_title, si.raw_dates, si.url = item.raw_title, item.raw_dates or {}, item.url
        si.title_clean = clean_title(item.raw_title)
        si.raw = {**(item.raw or {}), **{k: v for k, v in {
            "number_hint": item.number_hint, "notification_date_hint": item.notification_date_hint,
            "issue_date": item.issue_date, "publish_date": item.publish_date}.items() if v},
            "_context": item.context, "_expected_type": item.expected_type, "_original_name": item.original_name}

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

    def _find_ref(self, s: Session, country_id: int, series: str, number: str, ref_year: int | None,
                  ref_date: date | None) -> Document | None:
        """The document a citation points to. 'No. 3, dated the 27th December, 2024' is matched on number +
        exact notification date first (the number's year can be the next year, see number_year_basis); only then on
        number + year, and never to a document whose own date contradicts the cited date."""
        base = select(Document).where(Document.country_id == country_id, Document.number_series == series,
                                      Document.number == number)
        if ref_date is not None:
            hit = s.scalars(base.where(Document.notification_date == ref_date)).all()
            if len(hit) == 1:
                return hit[0]
        if ref_year is None:
            return None
        hit = s.scalar(base.where(Document.year == ref_year))
        if hit is not None and ref_date is not None and hit.notification_date not in (None, ref_date):
            return None
        return hit

    def _number_year(self, facts: Facts, item: ListedItem) -> tuple[int | None, str | None]:
        """(year of the official number, where it came from). With number_year_basis (e.g. 'issue_date') the year
        comes from that listing date: a notification dated 27 Dec 2024 but issued in the gazette on 1 Jan 2025 gets a
        2025 number (S.O. 3(E))."""
        basis = self.cfg.get("number_year_basis")
        if basis and iso(getattr(item, basis, None)):
            return iso(getattr(item, basis)).year, basis
        if facts.year:
            return facts.year, "notification_date"
        return None, None

    def _resolve_document(self, s: Session, country_id: int, facts: Facts, item: ListedItem, si: SourceItem,
                          f: File, default_doc_type: str | None = None,
                          file_notes: list[str] | None = None) -> tuple[Document, bool]:
        notes: list[str] = list(file_notes or [])
        extra: dict = dict(facts.extra)
        number = facts.number
        year, year_src = self._number_year(facts, item)
        basis = self.cfg.get("number_year_basis")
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
                year, year_src = fallback.year, "listing"
                notes.append(f"year {year} taken from listing dates; no date found in the file text")

        doc = None
        if number is not None:
            if basis and year_src != basis:
                # no gazette issue date (e.g. a regulator's copy): the same notice is the one with the same number AND
                # the same notification date; a same-number document with another date is a different notice
                if facts.notification_date:
                    doc = self._find_ref(s, country_id, number.series, number.number, None, facts.notification_date)
                if doc is not None:
                    year = doc.year
                else:
                    clash = self._find(s, country_id, number, year)
                    if clash is not None and clash.notification_date not in (None, facts.notification_date):
                        notes.append(f"number {number.display} with year {year} already belongs to document "
                                     f"{clash.id} (dated {clash.notification_date}); year left empty")
                        year = None
                    else:
                        doc = clash
                    if year is not None and doc is None:
                        notes.append(f"number year {year} assumed from the notification date (no gazette issue date)")
            else:
                doc = self._find(s, country_id, number, year)
            if doc is None:  # same notice already read from this very file under another year (rules changed)
                doc = s.scalar(select(Document).join(DocumentFile, DocumentFile.document_id == Document.id).where(
                    DocumentFile.file_id == f.id, Document.country_id == country_id,
                    Document.number_series == number.series, Document.number == number.number))
                if doc is not None and year is not None and doc.year != year:
                    if self._find(s, country_id, number, year) is None:
                        extra["year_changed_from"] = doc.year
                        doc.year = year
                    else:
                        notes.append(f"year {year} for {number.display} is taken by another document")
        if doc is None and si.document_id:
            prev = s.get(Document, si.document_id)
            if prev is not None and (prev.number is None or number is None):
                doc = prev
        if doc is None and number is None:  # same content seen before, e.g. under another source
            doc = s.scalar(select(Document).join(DocumentFile, DocumentFile.document_id == Document.id)
                           .where(DocumentFile.file_id == f.id, Document.country_id == country_id,
                                  Document.number.is_(None)))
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
            "year": year if number is not None else None,  # a year belongs to an official number only
            "notification_date": facts.notification_date or hint_date,
            "is_draft": facts.is_draft,
            "issuing_body": facts.issuing_body,
            "title": facts.title or clean_title(item.raw_title),
            "effective_date": facts.effective_date,
            "comment_deadline": facts.comment_deadline,
            "doc_type": (series_cfg or {}).get("doc_type") or item.doc_type_hint or default_doc_type,
        }
        if year_src == basis and basis and doc.year is not None and year is not None and doc.year != year:
            values["year"] = None  # handled above (moved if free, else noted); never reported as a plain conflict
        if facts.notification_date is None and hint_date:
            notes.append("notification date taken from the listing; not found in the file text")
        for k, v in values.items():
            cur = getattr(doc, k)
            if v is None:
                continue
            if cur is None:
                setattr(doc, k, v)
            elif k == "doc_type" and cur != v and number is not None and cur in (default_doc_type, "other"):
                setattr(doc, k, v)  # a generic type given while the number was unread yields to the series type
            elif cur != v and k not in ("title", "number_raw"):
                notes.append(f"{k}: stored {cur!r}, new file says {v!r}")
                extra.setdefault("conflicts", []).append({"field": k, "stored": str(cur), "new": str(v)})
        if doc.number is None and number is None and doc.year is not None:
            extra["year_cleared"] = doc.year
            doc.year = None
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
                if exists.ref_date is None and r.ref_date is not None:
                    exists.ref_date = r.ref_date
                continue
            target = self._find_ref(s, country_id, r.ref.series, r.ref.number, r.ref_year, r.ref_date)
            rel = DocumentRelation(relation_type=r.relation_type, evidence_document_id=doc.id, evidence_file_id=f.id,
                                   ref_side=r.ref_side, ref_series=r.ref.series, ref_number=r.ref.number,
                                   ref_year=r.ref_year, ref_date=r.ref_date, ref_raw=r.ref_raw,
                                   evidence_text=r.evidence, origin="text")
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
            if rel.ref_year is None and rel.ref_date is None:
                continue
            target = self._find_ref(s, country_id, rel.ref_series, rel.ref_number, rel.ref_year, rel.ref_date)
            if target is None:
                continue
            if rel.ref_side == "from":
                rel.from_document_id = target.id
            else:
                rel.to_document_id = target.id
            n += 1
        s.commit()
        return n
