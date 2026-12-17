"""The interface every scraper follows.

A scraper only knows its own website: it lists items and (optionally) knows how to fetch one. Everything else
(new/changed detection, download checks, hashing, storage, text, number/date reading, database) is done by the
shared pipeline in medtech.core.pipeline.

To add a scraper: subclass BaseSource, implement list_items(), and point a source in the country YAML at it:

    sources:
      - key: my_source
        name: Human readable name
        base_url: https://example.gov/
        scraper: medtech.sources.<country>.<module>:<Class>
        options: {...}        # free-form, passed to the scraper as self.options
"""

from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field

from medtech.core.http import HttpClient


@dataclass
class ListedItem:
    """One listing row exactly as the source shows it."""

    source_key: str  # stable id of the row on this source (e.g. gazette id, file id, URL)
    url: str | None  # where the file is fetched from (None if fetch() is overridden, e.g. local files)
    raw_title: str | None = None
    raw_dates: dict = field(default_factory=dict)  # as displayed, e.g. {"issue_date": "19-Aug-2026"}
    raw: dict = field(default_factory=dict)  # every other listing field, verbatim
    expected_type: str | None = "pdf"  # file extension the download must really be; None = accept anything
    # Optional hints parsed by the scraper. The pipeline prefers values read from the file itself and flags
    # any disagreement for review.
    number_hint: str | None = None
    notification_date_hint: str | None = None  # ISO yyyy-mm-dd
    issue_date: str | None = None  # ISO yyyy-mm-dd (listing-only facts, kept as they are)
    publish_date: str | None = None  # ISO yyyy-mm-dd
    doc_type_hint: str | None = None
    original_name: str | None = None
    # How to get back to the row (page number, button name, search window...). Stored, but NOT part of the
    # change check: it can differ between runs although the row itself is the same.
    context: dict = field(default_factory=dict)


class BaseSource(ABC):
    #: may the pipeline retry earlier failed/pending items that this run did not list again (e.g. because their
    #: window was already complete)? It rebuilds them from the stored row and calls fetch().
    retry_unlisted = True

    def __init__(self, country_cfg: dict, source_cfg: dict, http: HttpClient | None = None,
                 params: dict | None = None):
        self.country = country_cfg
        self.cfg = source_cfg
        self.key = source_cfg["key"]
        self.options = source_cfg.get("options") or {}
        self.http = http
        self.params = params or {}  # run options from the command line, e.g. {"mode": "daily", "date_from": ...}
        self.checkpoints = None  # set by the pipeline: medtech.core.checkpoints.CheckpointStore

    @abstractmethod
    def list_items(self) -> Iterable[ListedItem]:
        """Yield every listing row currently on the source."""

    def fetch(self, item: ListedItem) -> bytes:
        """Download one item. Override for multi-step downloads (e.g. a viewer page that wraps the file)."""
        if not item.url:
            raise ValueError(f"{self.key}: item {item.source_key} has no URL")
        return self.http.get(item.url).content


def load_scraper(path: str) -> type[BaseSource]:
    """'package.module:ClassName' -> class."""
    module, _, name = path.partition(":")
    cls = getattr(importlib.import_module(module), name)
    if not (isinstance(cls, type) and issubclass(cls, BaseSource)):
        raise TypeError(f"{path} is not a BaseSource subclass")
    return cls
