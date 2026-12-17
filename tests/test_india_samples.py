"""Load the step-1 sample PDFs (samples/) through the shared pipeline with the India config."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest
from sqlalchemy import select

from medtech.db.models import Document, DocumentRelation, File, FilePage
from medtech.sources.local import LocalFolderSource
from tests.conftest import ROOT, table_counts
from tests.helpers import make_pdf

EGAZETTE = ROOT / "samples" / "egazette"
pytestmark = pytest.mark.skipif(not list(EGAZETTE.glob("*.pdf")), reason="samples/egazette PDFs not present")


def docs(sessions) -> dict[str, Document]:
    with sessions() as s:
        return {f"{d.number_display}/{d.year}": d for d in s.scalars(select(Document))}


def test_egazette_samples_dates_and_drafts(india_pipeline, india_cfg, sessions):
    r = india_pipeline.run_source(LocalFolderSource(india_cfg, EGAZETTE))
    assert r.status == "success" and r.counts["documents_new"] == 4 and r.counts["files_new"] == 4
    d = docs(sessions)
    assert set(d) == {"G.S.R. 743(E)/2026", "G.S.R. 744(E)/2026", "G.S.R. 269(E)/2026", "G.S.R. 270(E)/2026"}
    for n in ("743(E)", "744(E)"):
        doc = d[f"G.S.R. {n}/2026"]
        assert doc.notification_date == dt.date(2026, 8, 14)
        assert doc.is_draft is False
        assert doc.issuing_body == "MINISTRY OF HEALTH AND FAMILY WELFARE"
        assert doc.doc_type == "rule"
    assert d["G.S.R. 743(E)/2026"].title == "Medical Devices (Second Amendment) Rules, 2026"
    assert d["G.S.R. 744(E)/2026"].title == "Medical Devices (Third Amendment) Rules, 2026"
    for n in ("269(E)", "270(E)"):
        doc = d[f"G.S.R. {n}/2026"]
        assert doc.is_draft is True
        assert doc.notification_date == dt.date(2026, 4, 10)
        assert doc.extra["comment_period_days"] == "thirty"
    # local files carry no gazette issue date, so the number's year is (honestly) only assumed
    assert all(x.review_notes == "number year 2026 assumed from the notification date (no gazette issue date)"
               for x in d.values())
    with sessions() as s:
        assert all(f.text_status == "text" and f.mime_type == "application/pdf" for f in s.scalars(select(File)))
        assert s.query(FilePage).count() == 3 + 5 + 3 + 5


def test_draft_to_final_links_with_evidence(india_pipeline, india_cfg, sessions):
    india_pipeline.run_source(LocalFolderSource(india_cfg, EGAZETTE))
    d = docs(sessions)
    with sessions() as s:
        rels = {(r.from_document_id, r.to_document_id): r for r in s.scalars(select(DocumentRelation))}
    assert len(rels) == 2
    for draft, final in (("270(E)", "743(E)"), ("269(E)", "744(E)")):
        r = rels[(d[f"G.S.R. {draft}/2026"].id, d[f"G.S.R. {final}/2026"].id)]
        assert r.relation_type == "finalised_as"
        assert r.evidence_text.startswith("Whereas a draft of certain rules")
        assert f"vide number G.S.R. {draft}, dated the 10th April, 2026" in r.evidence_text


def test_second_load_adds_nothing(india_pipeline, india_cfg, sessions):
    india_pipeline.run_source(LocalFolderSource(india_cfg, EGAZETTE))
    before = table_counts(sessions)
    r = india_pipeline.run_source(LocalFolderSource(india_cfg, EGAZETTE))
    after = table_counts(sessions)
    assert r.counts["documents_new"] == 0 and r.counts["files_new"] == 0 and r.counts["items_unchanged"] == 4
    assert {k: v for k, v in after.items() if k != "scrape_run"} == {k: v for k, v in before.items() if k != "scrape_run"}
    assert after["scrape_run"] == before["scrape_run"] + 1


def test_same_number_in_two_years_stays_two_documents(india_pipeline, india_cfg, sessions, tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    (old / "gsr270_2012.pdf").write_bytes(make_pdf(
        "MINISTRY OF HEALTH AND FAMILY WELFARE (Department of Health and Family Welfare)\n"
        "NOTIFICATION\nNew Delhi, the 30th March, 2012\nG.S.R. 270(E). In exercise of the powers conferred, "
        "the Central Government hereby makes the following rules."))
    india_pipeline.run_source(LocalFolderSource(india_cfg, old))
    india_pipeline.run_source(LocalFolderSource(india_cfg, EGAZETTE))
    d = docs(sessions)
    assert "G.S.R. 270(E)/2012" in d and "G.S.R. 270(E)/2026" in d
    assert d["G.S.R. 270(E)/2012"].id != d["G.S.R. 270(E)/2026"].id
    assert d["G.S.R. 270(E)/2012"].is_draft is False and d["G.S.R. 270(E)/2026"].is_draft is True
    with sessions() as s:  # 743(E) cites "270(E), dated the 10th April, 2026": it must link to the 2026 one
        r = s.scalar(select(DocumentRelation).where(DocumentRelation.to_document_id == d["G.S.R. 743(E)/2026"].id))
    assert r.from_document_id == d["G.S.R. 270(E)/2026"].id


def test_all_step1_samples_load(india_pipeline, india_cfg, sessions):
    """Every sample PDF (e-Gazette, CDSCO, the 279-page classification list) goes through without error."""
    r = india_pipeline.run_source(LocalFolderSource(india_cfg, ROOT / "samples"))
    assert r.status == "success", r
    with sessions() as s:
        merged = s.scalar(select(File).where(File.original_name == "MDmergeclassification15oct25.pdf"))
        if merged is not None:
            assert merged.page_count == 279 and merged.text_status == "partial"
            needs_ocr = s.query(FilePage).filter(FilePage.file_id == merged.id, FilePage.needs_ocr).count()
            assert needs_ocr == 90  # image-only pages flagged, not read (no OCR in this phase)
        # the CDSCO copy of 743(E) has the same bytes as the e-Gazette PDF: one file row, one document
        assert s.query(Document).filter(Document.number == "743(E)").count() == 1
    # identical copies under two names are one item, so a second load sees nothing new or changed
    r2 = india_pipeline.run_source(LocalFolderSource(india_cfg, ROOT / "samples"))
    assert r2.counts["items_changed"] == 0 and r2.counts["items_unchanged"] == r2.counts["items_found"]
    assert r2.counts["files_new"] == 0 and r2.counts["documents_new"] == 0
