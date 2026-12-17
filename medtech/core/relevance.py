"""Is a document about the collector's subject? Decided from the file text only (never the listing title).

Config (per country):

    relevance:
      strong: ['...']        # any match -> in_scope
      weak: ['...']          # only weak matches -> needs_review
      min_text_chars: 200    # less readable text than this -> needs_review ("no readable text")

out_of_scope = enough readable text and no strong or weak match. Nothing is ever deleted because of relevance.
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


class RelevanceClassifier:
    def __init__(self, country_cfg: dict):
        cfg = country_cfg.get("relevance") or {}
        self.enabled = bool(cfg)
        self.strong = [re.compile(p) for p in cfg.get("strong") or []]
        self.weak = [re.compile(p) for p in cfg.get("weak") or []]
        self.min_chars = int(cfg.get("min_text_chars", 200))

    def classify(self, raw_text: str) -> Relevance | None:
        if not self.enabled:
            return None
        text = flatten(raw_text or "")
        if len(re.sub(r"\s", "", text)) < self.min_chars:
            return Relevance("needs_review", reason="no readable text")
        for group, status in ((self.strong, "in_scope"), (self.weak, "needs_review")):
            hits = [m for p in group for m in p.finditer(text)]
            if hits:
                first = min(hits, key=lambda m: m.start())
                words = sorted({re.sub(r"\s+", " ", m.group(0)).lower() for m in hits})
                reason = None if status == "in_scope" else "only weak keywords"
                return Relevance(status, sentence_around(text, first.start(), first.end(), limit=300), words, reason)
        return Relevance("out_of_scope", reason="no subject keywords in readable text")


def stronger(a: str | None, b: str | None) -> str | None:
    """Combine two verdicts for the same document (e.g. two file versions): the more relevant one wins."""
    if a is None:
        return b
    if b is None:
        return a
    return a if RANK[a] >= RANK[b] else b
