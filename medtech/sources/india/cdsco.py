"""CDSCO scrapers (cdsco.gov.in, OpenCms): the Medical Device hub and the Gazette Notifications page.

Facts from steps 1 and 4 (docs/live_check_results.md, docs/step4_report.md):
- Listing pages are plain HTML tables (S.no, Title, Release Date, Download Pdf, Pdf Size); every row is in the page
  (client-side DataTables paging), so one GET reads a whole section.
- Table links go to download_file_division.jsp?num_id=<base64 id>; that answers with a small HTML page whose
  <iframe src> is the real file under /opencms/resources/UploadCDSCOWeb/2018/Upload<Section>Files/.
- cdsco.gov.in and www.cdsco.gov.in serve the same content: keys and stored URLs use one canonical host.
- Titles are kept exactly as shown; the pipeline stores a repaired copy (title_clean). Titles can be wrong (269/270
  swapped): numbers and dates come from the file text.
"""

from __future__ import annotations

import base64
import re
from collections.abc import Iterable
from datetime import datetime
from urllib.parse import unquote, urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup

from medtech.sources.base import BaseSource, ListedItem

FILE_EXT = re.compile(r"\.(pdf|docx?|xlsx?|pptx?|zip)$", re.I)


def parse_release_date(s: str | None) -> str | None:
    for fmt in ("%Y-%b-%d", "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime((s or "").strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


class CdscoBase(BaseSource):
    def __init__(self, country_cfg, source_cfg, http=None, params=None):
        super().__init__(country_cfg, source_cfg, http, params)
        self.host = self.options.get("canonical_host", "cdsco.gov.in")
        self.file_types = self.options.get("file_types", ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip"])
        self.limit = int(self.params.get("limit_per_section") or 0)  # stage-1 testing: N items per section

    def canonical(self, url: str) -> str:
        """Same URL on cdsco.gov.in and www.cdsco.gov.in -> one form (https, canonical host)."""
        p = urlparse(url)
        host, scheme = p.netloc.lower(), p.scheme
        if host in (self.host, "www." + self.host):
            host, scheme = self.host, "https"
        return urlunparse((scheme, host, p.path, "", p.query, ""))

    @staticmethod
    def num_id(href: str) -> str | None:
        m = re.search(r"num_id=([A-Za-z0-9+/=%]+)", href or "")
        if not m:
            return None
        try:
            return base64.b64decode(unquote(m.group(1))).decode("ascii")
        except Exception:  # noqa: BLE001  not base64: keep it as shown
            return unquote(m.group(1))

    def table_rows(self, table, page_url: str) -> list[dict]:
        rows = []
        header = [c.get_text(" ", strip=True) for c in table.select("tr")[0].select("th,td")]
        for tr in table.select("tr")[1:]:
            tds = tr.select("td")
            if len(tds) < 3:
                continue
            a = tr.select_one("a[href]")
            cells = {h: td.get_text(" ", strip=True) for h, td in zip(header, tds)}
            rows.append({"sno": cells.get("S.no"), "title": tds[1].get_text(" ", strip=True),
                         "release_date": cells.get("Release Date"), "size": cells.get("Pdf Size"),
                         "href": urljoin(page_url, a["href"]) if a else None})
        return rows

    def item_for_row(self, row: dict, section: str, sections: list[str]) -> ListedItem | None:
        if not row["href"]:
            return None
        nid = self.num_id(row["href"])
        key = f"num:{nid}" if nid else f"url:{self.canonical(row['href'])}"
        return ListedItem(
            source_key=key, url=self.canonical(row["href"]), raw_title=row["title"],
            raw_dates={"release_date": row["release_date"]},
            raw={"section": section, "sections": sections, "sno": row["sno"], "size": row["size"], "num_id": nid},
            expected_type=self.file_types, doc_type_hint=None,
            context={"listing_release_date_iso": parse_release_date(row["release_date"])},
        )

    def mark_sections(self, rows_and_sections) -> None:
        """Record, per listing section, how many rows the page shows and how many were handed to the pipeline
        (source_window rows 'section:<name>'), so listed vs stored can be checked from the database."""
        if not self.checkpoints:
            return
        handed: dict[str, int] = {}
        for _row, sections in rows_and_sections:
            for sec in sections:
                handed[sec] = handed.get(sec, 0) + 1
        for sec, shown in self.listing_counts.items():
            detail = f"limit {self.limit} per section" if self.limit else None
            self.checkpoints.mark(f"section:{sec}", "complete" if shown else "empty", expected=shown,
                                  listed=handed.get(sec, 0), detail=detail)

    def fetch(self, item: ListedItem) -> bytes:
        """download_file_division.jsp -> small HTML page with <iframe src> -> the file. Direct file links are fetched
        as they are. Tries the canonical host first, then the www host."""
        r = self.http.get(item.url)
        data = r.content
        if r.headers.get("Content-Type", "").lower().startswith("text/html") or data[:15].lstrip().lower().startswith(
                (b"<iframe", b"<!doctype", b"<html")):
            m = re.search(r"<iframe[^>]+src=['\"]([^'\"]+)", r.text, re.I)
            if not m:
                raise RuntimeError(f"no <iframe src> on the download page ({len(data)} bytes)")
            file_url = urljoin(item.url, m.group(1))
            item.context["file_url"] = self.canonical(file_url)
            item.original_name = unquote(urlparse(file_url).path.rsplit("/", 1)[-1])
            r = self.http.get(file_url)
            data = r.content
            if r.status_code == 404:  # some iframes lack the site's resource prefix (G.S.R. 1074(E) of 30 Oct 2018)
                path = urlparse(file_url).path
                for prefix in self.options.get("iframe_fallback_prefixes", []):
                    if not path.startswith(prefix):
                        alt = urljoin(file_url, prefix + path)
                        r2 = self.http.get(alt)
                        if r2.status_code == 200:
                            item.context["file_url"] = self.canonical(alt)
                            item.context["iframe_path_repaired"] = True
                            r, data = r2, r2.content
                            break
            if r.status_code != 200:
                raise RuntimeError(f"file {file_url}: HTTP {r.status_code}")
        else:
            item.original_name = item.original_name or unquote(urlparse(item.url).path.rsplit("/", 1)[-1])
        return data


class CdscoHubSource(CdscoBase):
    """Medical Device hub: the 4 tabs (Alerts, News, Public Notices, Gazette Notifications) and the side lists
    (Processes, Guideline, Approved Data). A file listed in two places is one item; both places are recorded."""

    def list_items(self) -> Iterable[ListedItem]:
        page_url = self.cfg["base_url"]
        soup = BeautifulSoup(self.http.get(page_url).content, "lxml")
        tabs = {b.get("data-bs-target", "").lstrip("#"): b.get_text(" ", strip=True)
                for b in soup.select("button[data-bs-target^='#tab']")}
        found: dict[str, tuple[dict, list[str]]] = {}
        order: list[str] = []
        self.listing_counts: dict[str, int] = {}
        self.skipped_links: list[str] = []
        for pane in soup.select("div.tab-pane"):
            section = tabs.get(pane.get("id"))
            table = pane.select_one("table")
            if not section or not table or section not in self.options.get("tabs", tabs.values()):
                continue
            rows = self.table_rows(table, page_url)
            self.listing_counts[section] = len(rows)
            for row in rows[: self.limit or None]:
                self._collect(found, order, row, section)
        for a in soup.select("a[href^='#collapse']"):
            section = a.get_text(" ", strip=True)
            if section not in self.options.get("side_lists", []):
                continue
            box = soup.select_one(a["href"])
            links = [x for x in box.select("a[href]")] if box else []
            files = [x for x in links if FILE_EXT.search(urlparse(urljoin(page_url, x["href"])).path)]
            self.skipped_links += [f"{section}: {x.get_text(' ', strip=True)[:60]} -> {x['href'][:80]}"
                                   for x in links if x not in files]
            self.listing_counts[section] = len(files)
            for x in files[: self.limit or None]:
                href = urljoin(page_url, x["href"])
                row = {"sno": None, "title": x.get_text(" ", strip=True) or unquote(href.rsplit("/", 1)[-1]),
                       "release_date": None, "size": None, "href": href}
                self._collect(found, order, row, section)
        for key in order:
            row, sections = found[key]
            item = self.item_for_row(row, sections[0], sections)
            if item:
                yield item
        self.mark_sections(found.values())

    def _collect(self, found: dict, order: list, row: dict, section: str) -> None:
        if not row["href"]:
            return
        nid = self.num_id(row["href"])
        key = f"num:{nid}" if nid else f"url:{self.canonical(row['href'])}"
        if key in found:
            if section not in found[key][1]:
                found[key][1].append(section)
            return
        found[key] = (row, [section])
        order.append(key)


class CdscoGazetteSource(CdscoBase):
    """CDSCO Gazette Notifications page: one table with every gazette copy CDSCO lists (all years)."""

    def list_items(self) -> Iterable[ListedItem]:
        page_url = self.cfg["base_url"]
        soup = BeautifulSoup(self.http.get(page_url).content, "lxml")
        table = soup.select_one("table")
        rows = self.table_rows(table, page_url) if table else []
        self.listing_counts = {"Gazette Notifications page": len(rows)}
        seen: set[str] = set()
        self.duplicate_rows = 0
        for row in rows[: self.limit or None]:
            item = self.item_for_row(row, "Gazette Notifications page", ["Gazette Notifications page"])
            if item and item.source_key in seen:
                self.duplicate_rows += 1
            elif item:
                seen.add(item.source_key)
                yield item
        self.mark_sections([(r, ["Gazette Notifications page"]) for r in rows[: self.limit or None] if r["href"]])
