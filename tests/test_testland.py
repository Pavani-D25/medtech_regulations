"""A made-up country, Testland, runs through the whole shared pipeline with only a YAML file and a scraper class.

Covers: new/unchanged detection, wrong file type, failed downloads retried on the next run, relations resolved
regardless of order, a changed file at the same URL kept as a second version, captcha stopping the source,
an interrupted run being safe to re-run, and listing-vs-file disagreements flagged for review.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import select

from medtech.core.http import HttpClient, HttpConfig
from medtech.core.pipeline import Pipeline
from medtech.db.models import Document, DocumentFile, DocumentRelation, File, ScrapeRun, SourceItem
from tests.conftest import table_counts
from tests.fake_server import FakeServer, ok
from tests.helpers import make_pdf
from tests.testland_source import TestlandSource

SHARED = Path(__file__).resolve().parent.parent / "medtech"


def decree(no: int, day: str, extra: str = "", draft: bool = False) -> bytes:
    kind = "DRAFT FOR PUBLIC CONSULTATION" if draft else "The Ministry of Health hereby decrees as follows."
    return make_pdf(f"OFFICIAL JOURNAL OF TESTLAND\nDecree No. {no}\nTitle: Rules on test devices {no}.\n"
                    f"{kind}\n{extra}\nDone at Testville on {day}\nMinistry of Health")


class World:
    """Fake Testland website: a JSON listing plus documents."""

    def __init__(self, srv: FakeServer):
        self.srv = srv
        self.rows: list[dict] = []
        srv.routes["/listing.json"] = lambda n: ok(json.dumps(self.rows).encode(), "application/json")

    def add(self, id_, path, route, title="t", published="2026-03-10", number=None):
        self.srv.routes[path] = route
        row = {"id": id_, "path": path, "title": title, "published": published}
        if number:
            row["number"] = number
        self.rows.append(row)

    def source(self, cfg) -> TestlandSource:
        src_cfg = {**cfg["sources"][0], "options": {"listing_url": self.srv.url + "/listing.json",
                                                    "server": self.srv.url}}
        return TestlandSource(cfg, src_cfg, HttpClient(HttpConfig.from_dict(cfg["http"])))


def pdf_route(data: bytes):
    return lambda n: ok(data, "application/pdf")


def doc_by_number(sessions, number: str) -> Document:
    with sessions() as s:
        return s.scalar(select(Document).where(Document.number == number))


def test_testland_full_pipeline(sessions, store, testland_cfg):
    pipe = Pipeline(sessions, testland_cfg, store)
    with FakeServer() as srv:
        w = World(srv)
        # listed before the decree it replaces: the relation must still resolve at the end of the run
        w.add("d7", "/d7.pdf", pdf_route(decree(7, "20 March 2026", "This decree replaces Decree No. 5 of 2026.")))
        w.add("d5", "/d5.pdf", pdf_route(decree(5, "5 March 2026")))
        w.add("d8", "/d8.pdf", pdf_route(decree(8, "1 April 2026", draft=True)))
        w.add("html", "/moved.pdf", lambda n: ok(b"<html><body>This page has moved</body></html>", "text/html"))
        w.add("broken", "/broken.pdf", lambda n: (503, {}, b"down"))

        r1 = pipe.run_source(w.source(testland_cfg))
        assert r1.status == "partial"
        assert r1.counts == dict(items_found=5, items_new=5, items_changed=0, items_unchanged=0, items_failed=2,
                                 files_new=3, documents_new=3, items_retried=0)
        d5, d7, d8 = (doc_by_number(sessions, n) for n in ("5", "7", "8"))
        assert (d5.number_display, d5.year, str(d5.notification_date), d5.is_draft) == \
            ("Decree No. 5", 2026, "2026-03-05", False)
        assert d8.is_draft is True and d7.doc_type == "decree" and d5.issuing_body == "Ministry of Health"
        with sessions() as s:
            rel = s.scalar(select(DocumentRelation))
            assert (rel.relation_type, rel.from_document_id, rel.to_document_id) == ("supersedes", d7.id, d5.id)
            assert "replaces Decree No. 5 of 2026" in rel.evidence_text
            failed = {i.source_key: i for i in s.scalars(select(SourceItem).where(SourceItem.download_status == "failed"))}
        assert set(failed) == {"html", "broken"}
        assert "expected pdf, got text/html" in failed["html"].download_error
        assert "503" in failed["broken"].download_error
        broken_hits = srv.hits["/broken.pdf"]

        # run 2: nothing new; failed items are retried
        r2 = pipe.run_source(w.source(testland_cfg))
        assert (r2.counts["items_unchanged"], r2.counts["items_failed"], r2.counts["files_new"],
                r2.counts["documents_new"]) == (3, 2, 0, 0)
        assert srv.hits["/broken.pdf"] > broken_hits
        assert srv.hits["/d5.pdf"] == 1  # unchanged items are not downloaded again

        # run 3: the site is fixed; the two failed items now succeed
        srv.routes["/broken.pdf"] = pdf_route(decree(9, "2 April 2026"))
        srv.routes["/moved.pdf"] = pdf_route(decree(10, "3 April 2026"))
        r3 = pipe.run_source(w.source(testland_cfg))
        assert r3.status == "success" and r3.counts["documents_new"] == 2 and r3.counts["items_failed"] == 0

        # same URL, new content: kept as a second file of the same document, old file untouched
        srv.routes["/d5.pdf"] = pdf_route(decree(5, "5 March 2026", "Corrected annex."))
        before = table_counts(sessions)
        r4 = pipe.run_source(w.source(testland_cfg), refetch=True)
        after = table_counts(sessions)
        assert r4.counts["files_new"] == 1 and r4.counts["documents_new"] == 0
        assert after["file"] == before["file"] + 1 and after["document"] == before["document"]
        with sessions() as s:
            files = s.scalars(select(File).join(DocumentFile).where(DocumentFile.document_id == d5.id)).all()
            assert len(files) == 2
            assert all((store.root / f.path).exists() for f in files)


def test_captcha_stops_the_source(sessions, store, testland_cfg):
    pipe = Pipeline(sessions, testland_cfg, store)
    with FakeServer() as srv:
        w = World(srv)
        w.add("a", "/a.pdf", pdf_route(decree(1, "1 May 2026")))
        w.add("gate", "/gate.pdf", lambda n: ok(b"<html><img src='captcha.jpg'> type the letters</html>", "text/html"))
        w.add("b", "/b.pdf", pdf_route(decree(2, "2 May 2026")))
        r = pipe.run_source(w.source(testland_cfg))
        assert r.status == "blocked" and "captcha" in r.error
        assert srv.hits["/b.pdf"] == 0  # nothing after the captcha is fetched
        with sessions() as s:
            gate = s.scalar(select(SourceItem).where(SourceItem.source_key == "gate"))
            assert gate.download_status == "pending"  # will be tried again next run


def test_interrupted_run_is_safe_to_rerun(sessions, store, testland_cfg):
    pipe = Pipeline(sessions, testland_cfg, store)
    with FakeServer() as srv:
        w = World(srv)
        w.add("a", "/a.pdf", pdf_route(decree(1, "1 May 2026")))
        w.add("b", "/b.pdf", pdf_route(decree(2, "2 May 2026")))
        src = w.source(testland_cfg)
        real_fetch = src.fetch

        def crash_on_b(item):
            if item.source_key == "b":
                raise KeyboardInterrupt  # simulates the process being killed mid-run
            return real_fetch(item)

        src.fetch = crash_on_b
        with pytest.raises(KeyboardInterrupt):
            pipe.run_source(src)
        with sessions() as s:
            assert s.scalar(select(ScrapeRun)).status == "running"
            assert s.scalar(select(SourceItem).where(SourceItem.source_key == "b")).download_status == "pending"

        r = pipe.run_source(w.source(testland_cfg))
        assert r.status == "success" and r.counts["items_unchanged"] == 1 and r.counts["documents_new"] == 1
        with sessions() as s:
            assert [x.status for x in s.scalars(select(ScrapeRun).order_by(ScrapeRun.id))] == ["interrupted", "success"]


def test_listing_disagreement_is_kept_and_flagged(sessions, store, testland_cfg):
    pipe = Pipeline(sessions, testland_cfg, store)
    with FakeServer() as srv:
        w = World(srv)
        w.add("x", "/x.pdf", pdf_route(decree(7, "20 March 2026")), number="Decree No. 99")
        pipe.run_source(w.source(testland_cfg))
    d = doc_by_number(sessions, "7")  # the file text wins
    assert d.review_status == "needs_review"
    assert d.extra["listing_number"] == "Decree No. 99"
    assert "differs from file text" in d.review_notes
    assert doc_by_number(sessions, "99") is None


def test_document_without_number_or_date(sessions, store, testland_cfg):
    pipe = Pipeline(sessions, testland_cfg, store)
    with FakeServer() as srv:
        w = World(srv)
        w.add("n", "/n.pdf", pdf_route(make_pdf("Press note about device safety week.")), title="Press note")
        r = pipe.run_source(w.source(testland_cfg))
    assert r.status == "success"
    with sessions() as s:
        d = s.scalar(select(Document))
        assert (d.number, d.number_series, d.year, d.notification_date, d.is_draft) == (None, None, None, None, None)
        assert d.title == "Press note" and d.doc_type == "notice"


def test_shared_code_has_no_country_specifics():
    banned = ["india", "egazette", "cdsco", "g.s.r", "gsr", "ministry of health", "new delhi", "testland"]
    offenders = []
    for p in list((SHARED / "core").rglob("*.py")) + list((SHARED / "db").rglob("*.py")) + \
            [SHARED / "sources" / "base.py", SHARED / "sources" / "local.py", SHARED / "cli.py"]:
        text = p.read_text(encoding="utf-8").lower()
        offenders += [f"{p.relative_to(SHARED)}: {w}" for w in banned if w in text]
    assert offenders == []
