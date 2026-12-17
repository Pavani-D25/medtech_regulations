"""Gazette text layouts found during the step-3 live runs (India config), and reprocessing stored files."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import select

from medtech.core.extract import FactExtractor
from medtech.db.models import Document, DocumentFile, Source, SourceItem
from medtech.sources.local import LocalFolderSource
from tests.helpers import make_pdf

BODY = " The Central Government hereby makes the following rules, namely. " * 4


def test_title_case_heading_and_number_far_from_start(india_cfg):
    # e.g. G.S.R. 135(E) of 16 Feb 2026: Hindi pages first, heading "Notification", date without "the"
    text = ("~ ~ ~ hindi part ~ " * 60 + " MINISTRY OF HEALTH AND FAMILY WELFARE (Department of Health and Family "
            "Welfare) Notification New Delhi, 16 February, 2026. G.S.R. 135(E).— Whereas a draft of certain "
            "rules further to amend the Drugs Rules, 1945 was published" + BODY)
    f = FactExtractor(india_cfg).facts(text)
    assert (f.number.display, f.notification_date) == ("G.S.R. 135(E)", dt.date(2026, 2, 16))


def test_space_before_comma_in_date(india_cfg):
    f = FactExtractor(india_cfg).facts("NOTIFICATION New Delhi, the 27th March , 2025 S.O. 203(E).—In "
                                       "exercise of the powers" + BODY)
    assert (f.number.display, f.notification_date) == ("S.O. 203(E)", dt.date(2025, 3, 27))


def test_dash_right_after_number_splits_two_orders(india_cfg):
    # e.g. AIIMS orders S.O. 3769(E) and S.O. 3770(E), 14 Aug 2025: "S.O. 3769(E)—In exercise"
    text = ("NOTIFICATION New Delhi, the 14th August, 2025 S.O. 3769(E)—In exercise of powers conferred by "
            "Section 4 of the AIIMS Act." + BODY + " NOTIFICATION New Delhi, the 14th August, 2025 S.O. 3770(E)— "
            "In supersession of Notification of Government of India dated 2nd December, 2022." + BODY)
    fs = FactExtractor(india_cfg).facts_all(text)
    assert [f.number.display for f in fs] == ["S.O. 3769(E)", "S.O. 3770(E)"]
    assert all(f.notification_date == dt.date(2025, 8, 14) for f in fs)


def test_cited_number_is_not_a_new_notification(india_cfg):
    text = ("NOTIFICATION New Delhi, the 14th August, 2026 G.S.R. 743(E).— Whereas a draft ... vide number "
            "G.S.R. 270(E), dated the 10th April, 2026 ... last amended vide notification number G.S.R. 165(E), "
            "dated 2nd March, 2026." + BODY)
    fs = FactExtractor(india_cfg).facts_all(text)
    assert [f.number.display for f in fs] == ["G.S.R. 743(E)"]


def test_reprocess_rereads_without_download_and_adds_nothing_twice(india_pipeline, india_cfg, sessions, tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "two.pdf").write_bytes(make_pdf(
        "NOTIFICATION\nNew Delhi, the 14th August, 2025\nS.O. 3769(E).- In exercise of powers about medical "
        "devices." + BODY + "\nNOTIFICATION\nNew Delhi, the 14th August, 2025\nS.O. 3770(E).- In supersession of "
        "the earlier order." + BODY))
    india_pipeline.run_source(LocalFolderSource(india_cfg, folder))
    with sessions() as s:
        assert s.query(Document).count() == 2
        # reprocess works per configured source: move the imported row under 'egazette' (registered by the run)
        eg = s.scalar(select(Source).where(Source.key == "egazette"))
        for si in s.scalars(select(SourceItem)):
            si.source_id = eg.id
        s.commit()
    r1 = india_pipeline.reprocess("egazette")
    r2 = india_pipeline.reprocess("egazette")
    assert r1["items"] == 1 and r1["documents_new"] == 0 and r1["failed"] == 0
    assert r2 == r1
    with sessions() as s:
        docs = s.scalars(select(Document).order_by(Document.number)).all()
        assert [d.number_display for d in docs] == ["S.O. 3769(E)", "S.O. 3770(E)"]
        assert [d.relevance for d in docs] == ["in_scope", "out_of_scope"]
        assert s.query(DocumentFile).count() == 2


import pytest  # noqa: E402

DATE_CASES = [  # exact spellings found in the live PDFs (see india.yaml)
    ("New Delhi, the 17th, June 2020 G.S.R. 389(E).—In", dt.date(2020, 6, 17)),
    ("New Delhi , the 18th February, 2021 G.S.R. 120(E).—In", dt.date(2021, 2, 18)),
    ("New Delhi, April 20th, 2018. S.O. 1794(E).— In", dt.date(2018, 4, 20)),
    ("New Delhi, the 21st Ocotber 2019 S.O. 3772(E).—In", dt.date(2019, 10, 21)),
    ("New Delhi, the 6thAugust, 2020 S.O. 2629(E).—In", dt.date(2020, 8, 6)),
    ("New Delhi, the 30th Janruary, 2023 G.S.R. 64(E).—In", dt.date(2023, 1, 30)),
    ("New Delhi, the, 21st November, 2023 G.S.R. 858(E).—The", dt.date(2023, 11, 21)),
    ("New Delhi, 8th the February, 2023 S.O. 627(E).—In", dt.date(2023, 2, 8)),
    ("New Delhi, the13th September, 2024 G.S.R. 572(E).—In", dt.date(2024, 9, 13)),
    ("New Delhi, the 31st Febtober, 2023 G.S.R. 9(E).—In", None),  # unknown month: stays NULL, no guess
]


@pytest.mark.parametrize("snippet,expected", DATE_CASES)
def test_real_date_spellings(india_cfg, snippet, expected):
    assert FactExtractor(india_cfg).facts("NOTIFICATION " + snippet + BODY).notification_date == expected


def test_so_with_dot_after_letters(india_cfg):
    f = FactExtractor(india_cfg).facts("NOTIFICATION New Delhi, the 23rd November, 2023 SO. 5041(E).—In "
                                       "pursuance of the Aadhaar Act" + BODY)
    assert f.number.display == "S.O. 5041(E)"


def test_draft_link_via_vide_notification_wording(india_cfg):
    text = ("NOTIFICATION New Delhi the 18th January, 2022 G.S.R. 19(E).—Whereas a draft of certain rules further "
            "to amend the Medical Devices Rules, 2017, was published as required under sub-section (1) of section 12, "
            "vide notification of the Government of India in the Ministry of Health and Family Welfare (Department "
            "of Health and Family Welfare) number G.S.R. 729(E), dated the 12th October, 2021, in the Gazette of "
            "India; now the Central Government hereby makes the following rules" + BODY)
    f = FactExtractor(india_cfg).facts(text)
    assert f.number.display == "G.S.R. 19(E)" and f.notification_date == dt.date(2022, 1, 18)
    [r] = f.relations
    assert (r.relation_type, r.ref.display, r.ref_year) == ("finalised_as", "G.S.R. 729(E)", 2021)
    assert r.evidence.startswith("Whereas a draft of certain rules")


def test_overprinted_bold_number_is_read(india_cfg):
    # Sept 2018 FDC file: the text layer repeats bold text 4 times
    text = ("NOTIFICATION NOTIFICATION NOTIFICATION NOTIFICATION New Delhi, the 7th September, 2018 S.O. 4482 S.O. "
            "4482 S.O. 4482 S.O. 4482(E). (E). (E). (E).—Whereas the Central Government is satisfied" + BODY +
            " NOTIFICATION NOTIFICATION New Delhi, the 7th September, 2018 S.O. 4483(E).—Whereas the use" + BODY)
    fs = FactExtractor(india_cfg).facts_all(text)
    assert [f.number.display for f in fs] == ["S.O. 4482(E)", "S.O. 4483(E)"]
