"""Relevance from file text (keywords and rules from india.yaml) and the number-suffix collision report."""

import pytest

from medtech.cli import suffix_collisions
from medtech.core.relevance import RelevanceClassifier, stronger
from medtech.db.models import Country, Document

FILLER = " The Central Government hereby makes the following rules, namely the rules shall apply." * 5


def test_strong_keyword_twice_is_in_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("Rules further to amend the Medical\nDevices Rules, 2017." + FILLER +
                                                " Licences for medical devices.")
    assert r.status == "in_scope" and r.keywords == ["medical devices"]
    assert "Medical Devices Rules, 2017" in r.evidence


def test_single_mention_in_title_or_opening_is_in_scope(india_cfg):
    c = RelevanceClassifier(india_cfg)
    text = "Rules further to amend the Medical Devices Rules, 2017." + FILLER
    assert c.classify(text, title="Medical Devices (Amendment) Rules, 2026").status == "in_scope"
    assert c.classify(text, lead="Whereas a draft of rules to amend the Medical Devices Rules").status == "in_scope"


def test_single_passing_mention_needs_review(india_cfg):
    # e.g. S.O. 3(E) of 27 Dec 2024: a nominee's job title "Head, Medical Devices & Technology Cell"
    r = RelevanceClassifier(india_cfg).classify(
        "Nominations to the Governing Body of NBEMS: Dr A, Head, Medical Devices & Technology Cell - Member." + FILLER,
        title=None, lead="In exercise of the powers conferred, the Central Government nominates the following")
    assert r.status == "needs_review" and "passing mention" in r.reason


def test_in_vitro_diagnostic_is_in_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("licence for in-vitro diagnostic kits" + FILLER,
                                                lead="licence for in-vitro diagnostic kits")
    assert r.status == "in_scope"


@pytest.mark.parametrize("phrase", [
    "In pursuance of sub-clause (iv) of clause (b) of section 3 of the Drugs and Cosmetics Act, 1940",
    "In pursuance of sub clause iv of clause b of section 3 of the Drugs and Cosmetics Act",
    "under section 3(b)(iv) of the Drugs and Cosmetics Act, 1940",
    "In pursuance of sub-clause(iv) of clause(b) of section 3 of the said Act"])
def test_devices_notified_as_drugs_are_in_scope(india_cfg, phrase):
    r = RelevanceClassifier(india_cfg).classify(
        phrase + ", the Central Government hereby specifies the following devices intended for use in human beings "
        "as drugs, namely: nebulizer, blood pressure monitoring device." + FILLER)
    assert r.status == "in_scope" and r.reason.startswith("matched rule")


def test_section_3b_iv_without_devices_is_not_automatically_in_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("In pursuance of sub-clause (iv) of clause (b) of section 3, the "
                                                "Central Government specifies the following substances." + FILLER)
    assert r.status != "in_scope"


@pytest.mark.parametrize("name", ["catheter", "coronary stents", "X-ray unit", "MRI scanner", "blood bags",
                                  "glucometer", "surgical gloves", "nebulizer", "condoms", "implantable"])
def test_device_name_alone_needs_review(india_cfg, name):
    r = RelevanceClassifier(india_cfg).classify(f"Price of {name} is fixed." + FILLER)
    assert (r.status, r.reason) == ("needs_review", "device name(s) only")


def test_weak_word_only_needs_review(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("standards for electrical devices in hospitals" + FILLER)
    assert (r.status, r.keywords, r.reason) == ("needs_review", ["devices"], "only weak keywords")


def test_no_readable_text_needs_review(india_cfg):
    assert RelevanceClassifier(india_cfg).classify("  \n 12 ").status == "needs_review"
    assert RelevanceClassifier(india_cfg).classify("").reason == "no readable text"


def test_no_device_words_is_out_of_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("Fixed dose combinations of drugs are prohibited." + FILLER)
    assert r.status == "out_of_scope" and r.evidence is None


def test_country_without_relevance_config_is_not_classified(testland_cfg):
    assert RelevanceClassifier(testland_cfg).classify("medical devices") is None


def test_stronger_verdict_wins():
    assert stronger("out_of_scope", "in_scope") == "in_scope"
    assert stronger("needs_review", "out_of_scope") == "needs_review"
    assert stronger(None, "out_of_scope") == "out_of_scope"


def test_suffix_collision_report(sessions):
    with sessions() as s:
        c = Country(code="IN", name="India")
        s.add(c)
        s.flush()
        for num in ("12", "12(E)", "13(E)"):
            s.add(Document(country_id=c.id, number_series="GSR", number=num, number_display=f"G.S.R. {num}",
                           year=2026, extra={}))
        s.add(Document(country_id=c.id, number_series="GSR", number="13", number_display="G.S.R. 13", year=2025,
                       extra={}))
        s.commit()
        lines = suffix_collisions(s)
    assert len(lines) == 1 and "G.S.R. 12 " in lines[0] and "G.S.R. 12(E)" in lines[0]
