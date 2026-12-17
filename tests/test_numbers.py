"""Number normaliser: every format seen live (docs/live_check_results.md section 4), patterns from india.yaml."""

import pytest

from medtech.core.numbers import NumberNormaliser

GSR_CASES = [
    ("G.S.R. 743(E)", "743(E)"),
    ("G.S.R 409(E)", "409(E)"),
    ("G.S.R.224(E)", "224(E)"),
    ("G.S.R.  269(E)", "269(E)"),
    ("G.S.R. 666 (E)", "666(E)"),
    ("G.S.R 810( E)", "810(E)"),
    ("GSR 754(E)", "754(E)"),
    ("GSR 754 (E)", "754(E)"),
    ("GSR1186(E)", "1186(E)"),
    ("GSR102E", "102(E)"),
    ("GSR 354 E", "354(E)"),
    ("GSR 43E", "43(E)"),
    ("G.S.R. \n270(E)", "270(E)"),  # split across a line break (as in the 743(E) PDF)
    ("G.S.R.\r\n 165(E)", "165(E)"),
    ("Finalization of draft notification GSR 756 E regarding", "756(E)"),
    ("G.S.R. 78(E)", "78(E)"),
]
SO_CASES = [
    ("S.O. 6380(E)", "6380(E)"),
    ("S.O.6381(E)", "6381(E)"),
    ("S.O 1851(E)", "1851(E)"),
    ("S.O. 5980 (E)", "5980(E)"),
    ("SO 2609(E)", "2609(E)"),
    ("SO2612(E)", "2612(E)"),
    ("SO 1468 (E)", "1468(E)"),
    ("S.O. 912(E)", "912(E)"),
]


@pytest.fixture(scope="module")
def norm(india_cfg_module):
    return NumberNormaliser(india_cfg_module["number_series"])


@pytest.fixture(scope="module")
def india_cfg_module():
    from medtech.config import load_country

    return load_country("india")


@pytest.mark.parametrize("raw,number", GSR_CASES)
def test_gsr_formats(norm, raw, number):
    m = norm.normalise(raw)
    assert m is not None, raw
    assert (m.series, m.number, m.display) == ("GSR", number, f"G.S.R. {number}")


@pytest.mark.parametrize("raw,number", SO_CASES)
def test_so_formats(norm, raw, number):
    m = norm.normalise(raw)
    assert m is not None, raw
    assert (m.series, m.number, m.display) == ("SO", number, f"S.O. {number}")


def test_gsr_and_so_stay_separate(norm):
    a, b = norm.normalise("G.S.R. 912(E)"), norm.normalise("S.O. 912(E)")
    assert (a.series, b.series) == ("GSR", "SO")
    assert a.number == b.number  # same digits, different series: never the same document


def test_with_and_without_extraordinary_suffix_differ(norm):
    assert norm.normalise("G.S.R. 12").number == "12"
    assert norm.normalise("G.S.R. 12(E)").number == "12(E)"


@pytest.mark.parametrize("text", ["ALSO 2 items", "ISO 13485:2016", "GSR in prose 12", "SO 12 units", "gsr 12(e)"])
def test_no_false_positives(norm, text):
    assert norm.normalise(text) is None


def test_find_all_in_running_text(norm):
    text = ("vide number G.S.R. \n270(E), dated the 10th April, 2026 ... last amended vide notification number "
            "G.S.R. 165(E) and S.O.6381(E); see also GSR102E")
    assert [m.display for m in norm.find_all(text)] == [
        "G.S.R. 270(E)", "G.S.R. 165(E)", "S.O. 6381(E)", "G.S.R. 102(E)"]
    assert norm.find_all(text)[0].raw == "G.S.R. \n270(E)"  # raw form is kept
