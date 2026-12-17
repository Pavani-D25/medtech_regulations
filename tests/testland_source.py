"""Scraper for the made-up country Testland: reads a JSON listing from the fake server. It uses only the public
BaseSource interface, exactly as a real country's scraper would."""

from __future__ import annotations

from medtech.sources.base import BaseSource, ListedItem


class TestlandSource(BaseSource):
    __test__ = False  # not a pytest test class

    def list_items(self):
        base = self.options["listing_url"]
        for row in self.http.get(base).json():
            yield ListedItem(
                source_key=row["id"],
                url=self.options["server"] + row["path"],
                raw_title=row["title"],
                raw_dates={"published": row["published"]},
                raw=row,
                number_hint=row.get("number"),
                publish_date=row["published"],
            )
