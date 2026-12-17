"""Identity of official numbers across years, copies without an issue date, citations by date, Hindi-only
numbers, and manual links (step 4, part A)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import select

from medtech.cli import main as cli_main
from medtech.db.models import Document, DocumentFile, DocumentRelation
from medtech.sources.base import BaseSource, ListedItem
from tests.helpers import make_pdf

BODY = " The Central Government hereby makes the following order, namely the order shall apply." * 4


class MemorySource(BaseSource):
    """Items held in memory: (key, pdf bytes, issue date or None)."""

    __test__ = False

    def __init__(self, cfg, key: str, items: list[tuple[str, bytes, str | None]]):
        super().__init__(cfg, {"key": key, "name": key}, http=None)
        self.items = {k: (d, i) for k, d, i in items}

    def list_items(self):
        for k, (_, issue) in self.items.items():
            yield ListedItem(source_key=k, url=None, raw_title=k, raw={"k": k}, issue_date=issue)

    def fetch(self, item):
        return self.items[item.source_key][0]


def notice(number: str, dated: str, extra: str = "") -> bytes:
    return make_pdf(f"NOTIFICATION\nNew Delhi, the {dated}\n{number}.- In exercise of the powers conferred, "
                    f"the Central Government nominates members. {extra}" + BODY)


def doc(sessions, number: str, year: int | None) -> Document | None:
    with sessions() as s:
        q = select(Document).where(Document.number == number)
        q = q.where(Document.year.is_(None)) if year is None else q.where(Document.year == year)
        return s.scalar(q)


def test_number_year_follows_the_gazette_issue_date(india_pipeline, india_cfg, sessions):
    # S.O. 3(E): dated 27 Dec 2024, issued 1 Jan 2025 -> 2025 series; another S.O. 3(E) issued in Jan 2024 exists
    src = MemorySource(india_cfg, "egazette", [
        ("a", notice("S.O. 3(E)", "27th December, 2024", "Governing body of NBEMS."), "2025-01-01"),
        ("b", notice("S.O. 3(E)", "2nd January, 2024", "Board of AIIMS."), "2024-01-02"),
    ])
    r = india_pipeline.run_source(src)
    assert r.counts["documents_new"] == 2
    d25, d24 = doc(sessions, "3(E)", 2025), doc(sessions, "3(E)", 2024)
    assert d25.notification_date == dt.date(2024, 12, 27) and d24.notification_date == dt.date(2024, 1, 2)
    assert d25.review_status == "auto" and d24.review_status == "auto"


def test_copy_without_issue_date_joins_by_number_and_date(india_pipeline, india_cfg, sessions):
    gazette = notice("S.O. 3(E)", "27th December, 2024", "Governing body of NBEMS.")
    india_pipeline.run_source(MemorySource(india_cfg, "egazette", [("a", gazette, "2025-01-01")]))
    copy = notice("S.O. 3(E)", "27th December, 2024", "Governing body of NBEMS. (regulator's copy)")
    r = india_pipeline.run_source(MemorySource(india_cfg, "copies", [("c", copy, None)]))
    assert r.counts["documents_new"] == 0  # attached to the same document, as a second file
    d = doc(sessions, "3(E)", 2025)
    with sessions() as s:
        assert s.query(DocumentFile).filter(DocumentFile.document_id == d.id).count() == 2


def test_copy_with_other_date_never_merges(india_pipeline, india_cfg, sessions):
    india_pipeline.run_source(MemorySource(india_cfg, "egazette", [
        ("a", notice("S.O. 5(E)", "3rd January, 2024"), "2024-01-03")]))
    # a regulator's copy of a DIFFERENT S.O. 5(E) dated 30 Dec 2024 (no issue date known): same number + assumed
    # year 2024, but another date -> not merged, year left empty, flagged
    r = india_pipeline.run_source(MemorySource(india_cfg, "copies", [
        ("c", notice("S.O. 5(E)", "30th December, 2024"), None)]))
    assert r.counts["documents_new"] == 1
    other = doc(sessions, "5(E)", None)
    assert other.notification_date == dt.date(2024, 12, 30) and other.review_status == "needs_review"
    assert "already belongs to document" in other.review_notes
    assert doc(sessions, "5(E)", 2024).notification_date == dt.date(2024, 1, 3)


def test_citation_resolves_by_number_and_cited_date(india_pipeline, india_cfg, sessions):
    draft = make_pdf("NOTIFICATION\nNew Delhi, the 27th December, 2024\nG.S.R. 3(E).- The following draft of "
                     "certain rules further to amend the Medical Devices Rules, 2017 is hereby published." + BODY)
    old = make_pdf("NOTIFICATION\nNew Delhi, the 2nd January, 2024\nG.S.R. 3(E).- The following draft of certain "
                   "rules further to amend the Drugs Rules is hereby published." + BODY)
    final = make_pdf("NOTIFICATION\nNew Delhi, the 1st March, 2025\nG.S.R. 150(E).- Whereas a draft of certain "
                     "rules further to amend the Medical Devices Rules, 2017, were published vide number G.S.R. "
                     "3(E), dated the 27th December, 2024; now the Central Government hereby makes the following "
                     "rules." + BODY)
    india_pipeline.run_source(MemorySource(india_cfg, "egazette", [
        ("old", old, "2024-01-02"), ("final", final, "2025-03-01"), ("draft", draft, "2025-01-01")]))
    with sessions() as s:
        rel = s.scalar(select(DocumentRelation))
        assert rel.ref_year == 2024 and rel.ref_date == dt.date(2024, 12, 27)
        assert rel.from_document_id == doc(sessions, "3(E)", 2025).id  # not the other G.S.R. 3(E) of 2024
        assert rel.to_document_id == doc(sessions, "150(E)", 2025).id


def test_hindi_only_file_gets_its_number(india_pipeline, india_cfg, sessions, tmp_path):
    hindi = ("शुद्धिपत्र नई दिल्"
             "ली, 1 मई, 2019 सा.का.नि. 349(अ).— "
             + "केंद्रीय सरकार " * 40)
    from medtech.core.extract import FactExtractor

    f = FactExtractor(india_cfg).facts(hindi)
    assert f.number.display == "G.S.R. 349(E)"


def test_english_number_wins_over_hindi(india_cfg):
    from medtech.core.extract import FactExtractor

    text = ("का.आ. 203(अ).— hindi version ... NOTIFICATION New Delhi, the 27th March, 2025 "
            "S.O. 203(E).—In exercise of the powers" + BODY)
    assert FactExtractor(india_cfg).facts(text).number.raw == "S.O. 203(E)"


def test_manual_link_command(india_pipeline, india_cfg, sessions, monkeypatch, test_engine):
    so = make_pdf("NOTIFICATION\nNew Delhi, the 23rd December, 2021\nS.O. 877(E).- The following draft of certain "
                  "rules further to amend Medical Device Rules, 2017 is hereby published." + BODY)
    gsr = make_pdf("NOTIFICATION\nNew Delhi, the 31st December, 2021\nG.S.R. 918(E).- Whereas a draft of certain "
                   "rules further to amend the Medical Devices Rules, 2017, was published vide notification of the "
                   "Government of India number G.S.R. 877(E), dated the 23rd December, 2021; now the Central "
                   "Government hereby makes the following rules." + BODY)
    india_pipeline.run_source(MemorySource(india_cfg, "egazette", [("s", so, "2021-12-23"), ("g", gsr, "2021-12-31")]))
    with sessions() as s:
        pending = s.scalar(select(DocumentRelation))
        assert pending.from_document_id is None  # "G.S.R. 877(E)" as written does not exist
    # the CLI uses the main sessionmaker; point it at the test database for this test
    import medtech.cli as cli

    monkeypatch.setattr(cli, "_sessions", lambda test=False: sessions)
    args = ["link", "--country", "india", "--from", "S.O. 877(E)", "--from-date", "2021-12-23", "--to",
            "G.S.R. 918(E)", "--to-date", "2021-12-31", "--note", "confirmed by the project owner"]
    assert cli_main(args) == 0
    assert cli_main(args) == 0  # idempotent
    with sessions() as s:
        manual = s.scalars(select(DocumentRelation).where(DocumentRelation.origin == "manual")).all()
        assert len(manual) == 1 and manual[0].note == "confirmed by the project owner"
        assert s.scalar(select(DocumentRelation).where(DocumentRelation.origin == "text")).note.startswith(
            "unresolved as written")
