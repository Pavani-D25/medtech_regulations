"""Read number, dates, draft status, issuing body, title and cross-references from document text.

Everything country-specific is a regex in the country config (section `facts` and `relations`); this module only
applies them. Unknown values stay None. Patterns run on whitespace-flattened text, so line breaks never matter.

    facts:
      number_anchor: '...'           # optional regex; the document's own number is the first one after it
      number_window: 400             # chars after the anchor to look in (default 400)
      own_number_follow: '...'       # optional regex tried right after a number: if it matches, that number
                                     # STARTS a notification (e.g. "No. 1.- In exercise"). A file with several
                                     # such numbers holds several notifications; each gets its own facts.
      own_number_lookback: 400       # chars before an own number that belong to it (heading, date)
      dates:
        notification_date: ['...']   # each needs (?P<day>) (?P<month>) (?P<year>); month = name or number
        effective_date: ['...']      # optional, same shape
        comment_deadline: ['...']    # optional, same shape
      draft_markers: ['...']         # any match -> is_draft = True
      final_markers: ['...']         # any match (and no draft marker) -> is_draft = False
      issuing_body: ['...']          # needs (?P<body>)
      title: ['...']                 # needs (?P<title>)
      extra:                         # stored in document.extra; pattern needs (?P<value>)
        name: '...'                  #   plain pattern, or
        other: {pattern: '...', when: draft}   # only for drafts (when: draft | final)
    relations:
      - type: finalised_as
        ref_side: from               # the cited document is the 'from' side; this document is the 'to' side
        pattern: '...'               # needs (?P<ref>) (cited number) and may have (?P<ref_day>/ref_month/ref_year);
                                     # an optional (?P<evidence>) group marks where the proving sentence starts
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from medtech.core.numbers import NumberMatch, NumberNormaliser
from medtech.core.text import flatten

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], start=1)}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
MONTHS["sept"] = 9


def make_date(day: str | None, month: str | None, year: str | None, month_names: dict | None = None) -> date | None:
    if not (day and month and year):
        return None
    names = {**MONTHS, **{k.lower(): v for k, v in (month_names or {}).items()}}
    m = int(month) if month.isdigit() else names.get(month.strip(".").lower())
    try:
        return date(int(year), int(m), int(day)) if m else None
    except ValueError:
        return None


@dataclass
class Relation:
    relation_type: str
    ref_side: str
    ref: NumberMatch | None
    ref_raw: str
    ref_year: int | None
    evidence: str


@dataclass
class Facts:
    number: NumberMatch | None = None
    notification_date: date | None = None
    effective_date: date | None = None
    comment_deadline: date | None = None
    is_draft: bool | None = None
    issuing_body: str | None = None
    title: str | None = None
    extra: dict = field(default_factory=dict)
    relations: list[Relation] = field(default_factory=list)
    segment_text: str = ""  # the part of the file this notification occupies (whole text if not split)

    @property
    def year(self) -> int | None:
        return self.notification_date.year if self.notification_date else None


class FactExtractor:
    def __init__(self, country_cfg: dict, normaliser: NumberNormaliser | None = None):
        self.cfg = country_cfg.get("facts") or {}
        self.rel_cfg = country_cfg.get("relations") or []
        self.month_names = country_cfg.get("month_names")
        self.numbers = normaliser or NumberNormaliser(country_cfg["number_series"])
        c = lambda pats: [re.compile(p) for p in (pats or [])]  # noqa: E731
        self.anchor = re.compile(self.cfg["number_anchor"]) if self.cfg.get("number_anchor") else None
        self.dates = {k: c(v) for k, v in (self.cfg.get("dates") or {}).items()}
        self.draft = c(self.cfg.get("draft_markers"))
        self.final = c(self.cfg.get("final_markers"))
        self.body = c(self.cfg.get("issuing_body"))
        self.title = c(self.cfg.get("title"))
        self.extra = {k: (re.compile(v if isinstance(v, str) else v["pattern"]),
                          None if isinstance(v, str) else v.get("when"))
                      for k, v in (self.cfg.get("extra") or {}).items()}
        self.relations = [(r, re.compile(r["pattern"])) for r in self.rel_cfg]
        self.follow = re.compile(self.cfg["own_number_follow"]) if self.cfg.get("own_number_follow") else None
        self.lookback = int(self.cfg.get("own_number_lookback", 400))

    def _date(self, pats: list[re.Pattern], text: str, start: int = 0) -> date | None:
        for p in pats:
            m = p.search(text, start)
            if m:
                d = make_date(m.group("day"), m.group("month"), m.group("year"), self.month_names)
                if d:
                    return d
        return None

    def own_number(self, text: str) -> tuple[NumberMatch | None, int]:
        """The document's own number: the first official number after the anchor (or in the whole text)."""
        start = 0
        if self.anchor:
            m = self.anchor.search(text)
            if m:
                start = m.end()
        window = text[start:start + int(self.cfg.get("number_window", 400))]
        hit = self.numbers.first(window)
        if hit is None:  # no anchor, or nothing right after it: first number anywhere in the text
            hit = self.numbers.first(text)
        return hit, start

    def own_numbers(self, text: str) -> list[NumberMatch]:
        """Numbers that start a notification (per own_number_follow), first occurrence of each."""
        if not self.follow:
            return []
        out, seen = [], set()
        for n in self.numbers.find_all(text):
            if self.follow.match(text, n.end) and (n.series, n.number) not in seen:
                seen.add((n.series, n.number))
                out.append(n)
        return out

    def facts_all(self, raw_text: str) -> list[Facts]:
        """One Facts per notification in the file. Files without a recognisable notification start give one Facts
        for the whole text (the classic single-document reading)."""
        text = flatten(raw_text)
        own = self.own_numbers(text)
        if len(own) <= 1:
            return [self.facts(raw_text)]
        # each notification starts at its heading (the anchor just before its number), else at the number
        starts = []
        for i, n in enumerate(own):
            lo = max(own[i - 1].end if i else 0, n.start - self.lookback)
            heads = list(self.anchor.finditer(text, lo, n.start)) if self.anchor else []
            starts.append(heads[-1].start() if heads else (0 if i == 0 else n.start))
        starts[0] = 0  # anything before the first notification (title page, Hindi version) belongs to it
        out = []
        for i, n in enumerate(own):
            end = starts[i + 1] if i + 1 < len(own) else len(text)
            out.append(self._segment_facts(text, starts[i], n, end))
        return out

    def _segment_facts(self, text: str, start: int, n: NumberMatch, end: int) -> Facts:
        seg = text[start:end]
        f = Facts(number=n, segment_text=seg)
        before = [m for p in self.dates.get("notification_date", []) for m in p.finditer(text, start, n.start)]
        if before:
            m = max(before, key=lambda x: x.start())
            f.notification_date = make_date(m.group("day"), m.group("month"), m.group("year"), self.month_names)
        if f.notification_date is None:
            f.notification_date = self._date(self.dates.get("notification_date", []), seg)
        self._fill(f, seg, text)
        return f

    def facts(self, raw_text: str) -> Facts:
        text = flatten(raw_text)
        f = Facts(segment_text=text)
        own = self.own_numbers(text)
        f.number, start = (own[0], max(0, own[0].start - self.lookback)) if own else self.own_number(text)
        f.notification_date = self._date(self.dates.get("notification_date", []), text, start) or \
            self._date(self.dates.get("notification_date", []), text)
        self._fill(f, text, text)
        return f

    def _fill(self, f: Facts, text: str, whole: str) -> None:
        """Draft status, issuing body, title, extras and relations from `text` (body falls back to `whole`)."""
        f.effective_date = self._date(self.dates.get("effective_date", []), text)
        f.comment_deadline = self._date(self.dates.get("comment_deadline", []), text)
        if any(p.search(text) for p in self.draft):
            f.is_draft = True
        elif any(p.search(text) for p in self.final):
            f.is_draft = False
        for p in self.body:
            m = p.search(text) or p.search(whole)
            if m:
                f.issuing_body = m.group("body").strip(" ,")
                break
        for p in self.title:
            m = p.search(text)
            if m:
                f.title = m.group("title").strip()
                break
        for name, (p, when) in self.extra.items():
            if when and (f.is_draft is not (when == "draft")):
                continue
            m = p.search(text)
            if m:
                f.extra[name] = m.group("value")
        f.relations = self.find_relations(text)

    def find_relations(self, text: str) -> list[Relation]:
        out = []
        for rc, p in self.relations:
            for m in p.finditer(text):
                ref = self.numbers.normalise(m.group("ref"))
                g = m.groupdict()
                ref_date = make_date(g.get("ref_day"), g.get("ref_month"), g.get("ref_year"), self.month_names)
                year = ref_date.year if ref_date else (int(g["ref_year"]) if g.get("ref_year") else None)
                if "evidence" in p.groupindex and m.group("evidence"):
                    evidence = sentence_around(text, m.start("evidence"), m.end(), left_fixed=True)
                else:
                    evidence = sentence_around(text, m.start(), m.end())
                out.append(Relation(rc["type"], rc.get("ref_side", "to"), ref, m.group("ref"), year, evidence))
        return out


def sentence_around(text: str, start: int, end: int, limit: int = 600, left_fixed: bool = False) -> str:
    """The sentence (or clause) that contains text[start:end]: back to the previous '. ' (unless left_fixed) and
    forward to the next ';' or '. ', each within `limit` characters."""
    if left_fixed:
        left = start
    else:
        left = text.rfind(". ", max(0, start - limit), start)
        left = left + 2 if left >= 0 else max(0, start - limit)
    m = re.compile(r";|\.\s").search(text, end, min(len(text), end + limit))
    right = m.start() + 1 if m else min(len(text), end + limit)
    return text[left:right].strip()
