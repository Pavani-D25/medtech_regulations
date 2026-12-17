"""Official-number normaliser. All series, patterns and canonical forms come from the country config.

Config shape (per country):

    number_series:
      - key: DEC                       # stored in document.number_series
        display: "Decree No. {number}" # canonical printed form
        doc_type: rule                 # optional default document type for this series
        patterns:                      # regexes; must define (?P<num>...) and may define (?P<suffix>...)
          - '...'
        suffixes: {"X": "(X)"}         # optional: normalise the captured suffix (key = suffix with
                                       # spaces/brackets removed, upper-case) -> text appended to the number
        fallback_patterns: ['...']     # optional: another script/language, used ONLY when a text has no match
                                       # for any series' main patterns (see NumberNormaliser(fallback=True))

Whitespace in the text (including line breaks) is matched by the patterns' own \\s, so a number split across a
line break is found as long as the pattern allows \\s there.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NumberMatch:
    series: str
    number: str  # normalised number within the series, e.g. "12(X)"
    display: str  # canonical printed form, e.g. "Decree No. 12(X)"
    raw: str  # exactly as matched in the text
    start: int
    end: int


class NumberNormaliser:
    def __init__(self, series_config: list[dict], fallback: bool = False):
        self.series = []
        for s in series_config:
            flags = 0 if s.get("case_sensitive", True) else re.I
            pats = [re.compile(p, flags) for p in (s.get("fallback_patterns") or [] if fallback else s["patterns"])]
            for p in pats:
                if "num" not in p.groupindex:
                    raise ValueError(f"series {s['key']}: pattern without (?P<num>...): {p.pattern}")
            self.series.append((s, pats))

    def _make(self, s: dict, m: re.Match) -> NumberMatch:
        num = str(int(m.group("num")))  # drop leading zeros
        suffix = ""
        if "suffix" in m.re.groupindex and m.group("suffix"):
            key = re.sub(r"[\s()\[\]]", "", m.group("suffix")).upper()
            suffix = (s.get("suffixes") or {}).get(key, key)
        number = f"{num}{suffix}"
        return NumberMatch(
            series=s["key"],
            number=number,
            display=s.get("display", "{series} {number}").format(series=s["key"], number=number),
            raw=m.group(0),
            start=m.start(),
            end=m.end(),
        )

    def find_all(self, text: str) -> list[NumberMatch]:
        """Every official number in the text, left to right, without overlaps (earliest, then longest wins)."""
        found = [self._make(s, m) for s, pats in self.series for p in pats for m in p.finditer(text)]
        found.sort(key=lambda x: (x.start, -(x.end - x.start)))
        out: list[NumberMatch] = []
        for f in found:
            if not out or f.start >= out[-1].end:
                out.append(f)
        return out

    def first(self, text: str) -> NumberMatch | None:
        hits = self.find_all(text)
        return hits[0] if hits else None

    def normalise(self, raw: str) -> NumberMatch | None:
        """Normalise a single number written any supported way, e.g. 'Dec.12 X' -> 'Decree No. 12(X)'."""
        return self.first(raw or "")

    def series_config(self, key: str) -> dict | None:
        return next((s for s, _ in self.series if s["key"] == key), None)
