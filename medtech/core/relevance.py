"""Is a document about the collector's subject? Decided from the file text only (never the listing title).

Config (per country):

    relevance:
      strong: ['...']            # subject phrases, e.g. "medical device(s)"
      min_strong_mentions: 2     # a strong phrase counts as in_scope only if it occurs this often, or appears in
                                 # the notice's own title or opening (lead); a single passing mention elsewhere
                                 # -> needs_review
      sequences:                 # in_scope when the patterns occur in this order, each within `within` chars of
        - name: '...'            # the previous one (e.g. "section 3(b)(iv)" ... "devices": devices notified as drugs)
          patterns: ['...', '...']
          within: 800
      device_names: ['...']      # a device name alone -> needs_review
      weak: ['...']              # only weak words -> needs_review
      min_text_chars: 200        # less readable text than this -> needs_review ("no readable text")

out_of_scope = enough readable text and none of the above. Nothing is ever deleted because of relevance.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from medtech.core.extract import sentence_around
from medtech.core.text import flatten

RANK = {"in_scope": 3, "needs_review": 2, "out_of_scope": 1}


@dataclass
class Relevance:
    status: str  # in_scope | needs_review | out_of_scope
    evidence: str | None = None
    keywords: list[str] = field(default_factory=list)
    reason: str | None = None


def _words(hits: list[re.Match]) -> list[str]:
    return sorted({re.sub(r"\s+", " ", m.group(0)).lower() for m in hits})


class RelevanceClassifier:
    def __init__(self, country_cfg: dict):
        cfg = country_cfg.get("relevance") or {}
        self.enabled = bool(cfg)
        c = lambda pats: [re.compile(p) for p in (pats or [])]  # noqa: E731
        self.strong = c(cfg.get("strong"))
        self.weak = c(cfg.get("weak"))
        self.devices = c(cfg.get("device_names"))
        self.sequences = [(s["name"], c(s["patterns"]), int(s.get("within", 800))) for s in cfg.get("sequences") or []]
        self.min_chars = int(cfg.get("min_text_chars", 200))
        self.min_mentions = int(cfg.get("min_strong_mentions", 1))

    def _sequence(self, text: str) -> tuple[str, re.Match] | None:
        for name, pats, within in self.sequences:
            for first in pats[0].finditer(text):
                pos, ok = first.end(), True
                for p in pats[1:]:
                    m = p.search(text, pos, min(len(text), pos + within))
                    if not m:
                        ok = False
                        break
                    pos = m.end()
                if ok:
                    return name, first
        return None

    def classify(self, raw_text: str, title: str | None = None, lead: str | None = None) -> Relevance | None:
        if not self.enabled:
            return None
        text = flatten(raw_text or "")
        if len(re.sub(r"\s", "", text)) < self.min_chars:
            return Relevance("needs_review", reason="no readable text")
        seq = self._sequence(text)
        if seq:
            name, m = seq
            return Relevance("in_scope", sentence_around(text, m.start(), m.end(), limit=300), [name],
                             reason=f"matched rule '{name}'")
        hits = [m for p in self.strong for m in p.finditer(text)]
        if hits:
            first = min(hits, key=lambda m: m.start())
            ev = sentence_around(text, first.start(), first.end(), limit=300)
            in_title = any(p.search(title or "") for p in self.strong)
            in_lead = any(p.search(flatten(lead or "")) for p in self.strong)
            if len(hits) >= self.min_mentions or in_title or in_lead:
                return Relevance("in_scope", ev, _words(hits))
            return Relevance("needs_review", ev, _words(hits),
                             reason=f"only {len(hits)} passing mention(s), not in the notice's title or opening")
        for group, reason in ((self.devices, "device name(s) only"), (self.weak, "only weak keywords")):
            found = [m for p in group for m in p.finditer(text)]
            if found:
                first = min(found, key=lambda m: m.start())
                return Relevance("needs_review", sentence_around(text, first.start(), first.end(), limit=300),
                                 _words(found), reason=reason)
        return Relevance("out_of_scope", reason="no subject keywords in readable text")


def stronger(a: str | None, b: str | None) -> str | None:
    """Combine two verdicts for the same document (e.g. two file versions): the more relevant one wins."""
    if a is None:
        return b
    if b is None:
        return a
    return a if RANK[a] >= RANK[b] else b
