"""Relevance from file text (keywords from india.yaml) and the number-suffix collision report."""

from medtech.cli import suffix_collisions
from medtech.core.relevance import RelevanceClassifier, stronger
from medtech.db.models import Country, Document

FILLER = " The Central Government hereby makes the following rules, namely the rules shall apply." * 5


def test_strong_keyword_is_in_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("Rules further to amend the Medical\nDevices Rules, 2017." + FILLER)
    assert r.status == "in_scope" and r.keywords == ["medical devices"]
    assert "Medical Devices Rules, 2017" in r.evidence


def test_in_vitro_diagnostic_is_in_scope(india_cfg):
    r = RelevanceClassifier(india_cfg).classify("licence for in-vitro diagnostic kits" + FILLER)
    assert r.status == "in_scope"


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
