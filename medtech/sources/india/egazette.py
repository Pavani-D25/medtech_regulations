"""e-Gazette of India scraper (egazette.gov.in), "Search by Gazette Category" over plain HTTP.

What each run does, per search in india.yaml (e.g. MoHFW + Part II Sec 3(i)):
- backfill mode (default): monthly windows from options.start_date (or --from) to today (or --to). A window that
  was read completely and has had time to settle (see daily_lookback_days) is skipped, so an interrupted backfill
  resumes; --force re-reads everything.
- daily mode: one window covering the last daily_lookback_days days, always re-read (items can appear online days
  after their issue date).
Every page of a window is read, and the rows read must equal the site's "Total No. of Gazettes"; otherwise the
window is retried with a fresh session and finally recorded as failed (never as empty). The site's date filter
works on the ISSUE date (checked live 17 Dec 2026).

PDF download: the ID-based URL first (WriteReadData/<year>/<id>.pdf; older rows show "NOT available ( id )" instead
of a CG-DL-E id), then the row's own download button, which leads to ViewPDF.aspx with the real path.
"""

from __future__ import annotations

import calendar
import re
from urllib.parse import urljoin
from collections.abc import Iterable, Iterator
from datetime import date, datetime, timedelta

from medtech.core.http import HttpClient, SourceBlocked
from medtech.sources.base import BaseSource, ListedItem
from medtech.sources.india.egazette_session import EGazetteError, EGazetteSession, ResultPage


class WindowError(RuntimeError):
    pass


def months(start: date, end: date) -> Iterator[tuple[date, date]]:
    y, m = start.year, start.month
    while date(y, m, 1) <= end:
        first, last = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
        yield max(first, start), min(last, end)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def parse_site_date(s: str | None) -> date | None:
    try:
        return datetime.strptime((s or "").strip(), "%d-%b-%Y").date()
    except ValueError:
        return None


class EGazetteSource(BaseSource):
    def __init__(self, country_cfg: dict, source_cfg: dict, http: HttpClient | None = None,
                 params: dict | None = None):
        super().__init__(country_cfg, source_cfg, http, params)
        o = self.options
        self.base_url = source_cfg["base_url"]
        self.date_fmt = o.get("date_format", "%d-%b-%Y")
        self.id_patterns = [re.compile(p) for p in o["gazette_id_patterns"]]
        self.pdf_template = o["pdf_url_template"]
        self.viewer_path = o.get("viewer_path", "ViewPDF.aspx")
        self.viewer_pdf = re.compile(o.get("viewer_pdf_pattern", r"WriteReadData/\d{4}/[^\"'<>]+?\.pdf"))
        self.lookback = int(o.get("daily_lookback_days", 45))
        self.window_attempts = int(o.get("window_attempts", 3))
        self.max_pages = int(o.get("max_pages_per_window", 200))
        self.searches = [s for s in o["searches"] if s.get("enabled", True)]
        if self.params.get("search"):
            self.searches = [s for s in o["searches"] if s["key"] == self.params["search"]]
        self.window_errors: list[str] = []  # read by the pipeline: makes the run 'partial'
        self.window_log: list[dict] = []  # one entry per window, for reports
        self._session: EGazetteSession | None = None

    # ---------------------------------------------------------------------------------------------- windows
    def _windows(self) -> list[tuple[str, date, date, bool]]:
        """(key suffix, start, end, may_skip) for this run."""
        today = date.today()
        if self.params.get("mode") == "daily":
            start = today - timedelta(days=self.lookback)
            return [(f"daily:{start}:{today}", start, today, False)]
        start = date.fromisoformat(self.params.get("date_from") or self.options.get("start_date", "2017-01-01"))
        end = date.fromisoformat(self.params.get("date_to") or today.isoformat())
        out = []
        for a, b in months(start, min(end, today)):
            full = a.day == 1 and b == date(b.year, b.month, calendar.monthrange(b.year, b.month)[1])
            out.append((f"{a:%Y-%m}" if full else f"{a}:{b}", a, b, not self.params.get("force")))
        return out

    def list_items(self) -> Iterable[ListedItem]:
        for search in self.searches:
            for suffix, a, b, may_skip in self._windows():
                key = f"{search['key']}:{suffix}"
                if may_skip and self.checkpoints and self.checkpoints.is_settled(key, self.lookback):
                    self.window_log.append({"key": key, "status": "skipped (settled)"})
                    continue
                try:
                    rows, total = self._read_window(search, a, b)
                except SourceBlocked:
                    raise
                except Exception as e:  # noqa: BLE001  recorded as failed, never as empty
                    msg = f"{key}: {type(e).__name__}: {e}"
                    self.window_errors.append(msg)
                    self.window_log.append({"key": key, "status": "failed", "error": str(e)})
                    if self.checkpoints:
                        self.checkpoints.mark(key, "failed", a, b, detail=msg)
                    continue
                for row, page_no in rows:
                    yield self._item(search, row, page_no, a, b)
                # reached only after the pipeline processed every row of the window
                status = "empty" if total == 0 else "complete"
                self.window_log.append({"key": key, "status": status, "rows": len(rows), "total": total})
                if self.checkpoints:
                    self.checkpoints.mark(key, status, a, b, expected=total, listed=len(rows))

    def _read_window(self, search: dict, a: date, b: date) -> tuple[list[tuple[dict, int]], int]:
        last: Exception | None = None
        for _attempt in range(self.window_attempts):
            try:
                return self._read_window_once(search, a, b)
            except (EGazetteError, WindowError) as e:
                last = e
                self._session = None  # start again with a fresh session
        raise WindowError(f"gave up after {self.window_attempts} attempts: {last}")

    def session(self) -> EGazetteSession:
        if self._session is None:
            self._session = EGazetteSession(self.http, self.base_url)
        return self._session

    def _search(self, sess: EGazetteSession, search: dict, a: date, b: date) -> ResultPage:
        return sess.search(search["category"], search["ministry_value"], search["part_value"],
                           a.strftime(self.date_fmt), b.strftime(self.date_fmt))

    def _read_window_once(self, search: dict, a: date, b: date) -> tuple[list[tuple[dict, int]], int]:
        sess = self.session()
        page = self._search(sess, search, a, b)
        if page.kind == "empty":
            return [], 0
        if page.kind != "results":
            raise WindowError(f"{page.kind}: {page.message}")
        total = page.total
        rows = [(r, 1) for r in page.rows]
        n = 1
        while len(rows) < total:
            n += 1
            if n > self.max_pages:
                raise WindowError(f"more than {self.max_pages} pages")
            page = sess.goto_page(page, n)
            if page.kind != "results" or not page.rows:
                raise WindowError(f"page {n}: {page.kind}: {page.message}")
            rows += [(r, n) for r in page.rows]
        ids = {r["UGID"] for r, _ in rows}
        if len(rows) != total or len(ids) != total:
            raise WindowError(f"read {len(rows)} rows ({len(ids)} distinct) but the site says {total}")
        if any(r["PartSection"] != search["part_label"] for r, _ in rows):
            raise WindowError("rows from another Part & Section in the result")
        return rows, total

    # ----------------------------------------------------------------------------------------------- rows
    def gazette_id(self, ugid: str) -> tuple[str | None, int | None]:
        """(file id, year from the id) for 'CG-DL-E-21082026-275637' or 'NOT available ( 173925 )'."""
        for p in self.id_patterns:
            m = p.search(ugid or "")
            if m:
                g = m.groupdict()
                return g.get("id"), int(g["yyyy"]) if g.get("yyyy") else None
        return None, None

    def _item(self, search: dict, row: dict, page_no: int, a: date, b: date) -> ListedItem:
        file_id, id_year = self.gazette_id(row["UGID"])
        issue, publish = parse_site_date(row["IssueDate"]), parse_site_date(row["PublishDate"])
        years = [y for y in (id_year, publish.year if publish else None, issue.year if issue else None) if y]
        candidates = list(dict.fromkeys(urljoin(self.base_url, self.pdf_template.format(year=y, id=file_id))
                                        for y in years)) if file_id else []
        return ListedItem(
            source_key=f"egz:{file_id}" if file_id else f"egz:ugid:{row['UGID']}",
            url=candidates[0] if candidates else None,
            raw_title=row["Subject"],
            raw_dates={"issue_date": row["IssueDate"], "publish_date": row["PublishDate"]},
            raw={"gazette_id": row["UGID"], "file_id": file_id, "ministry": row["Ministry"],
                 "department": row["Department"], "office": row["Office"], "subject": row["Subject"],
                 "metadata": row["metadata"], "category": row["Category"], "part_section": row["PartSection"],
                 "file_size": row["FileSize"], "search": search["key"]},
            issue_date=issue.isoformat() if issue else None,
            publish_date=publish.isoformat() if publish else None,
            original_name=f"{file_id}.pdf" if file_id else None,
            context={"search": search["key"], "window_from": a.isoformat(), "window_to": b.isoformat(),
                     "page": page_no, "button": row.get("download_button"), "candidates": candidates},
        )

    # --------------------------------------------------------------------------------------------- download
    def fetch(self, item: ListedItem) -> bytes:
        tried = []
        for url in item.context.get("candidates") or ([item.url] if item.url else []):
            r = self.http.get(url, gate=False)
            if r.status_code == 200 and r.content[:1024].lstrip().startswith(b"%PDF"):
                return r.content
            self.http.check_gate_bytes(r.content, url)
            tried.append(f"{url} -> HTTP {r.status_code} {r.headers.get('Content-Type')}")
        data = self._fetch_via_button(item, tried)
        if data is not None:
            return data
        raise RuntimeError("no PDF: " + " | ".join(tried))

    def _fetch_via_button(self, item: ListedItem, tried: list[str]) -> bytes | None:
        """Re-run the row's search in a separate session, press its download button, read ViewPDF.aspx."""
        ctx = item.context
        search = next((s for s in self.options["searches"] if s["key"] == ctx.get("search")), None)
        if not search or not ctx.get("window_from"):
            tried.append("button: no search context")
            return None
        http = HttpClient(self.http.cfg)  # own cookies: does not disturb the listing session
        sess = EGazetteSession(http, self.base_url)
        page = self._search(sess, search, date.fromisoformat(ctx["window_from"]), date.fromisoformat(ctx["window_to"]))
        n = 1
        while page.kind == "results":
            row = next((r for r in page.rows if r["UGID"] == item.raw.get("gazette_id")), None)
            if row:
                sess.press_download(page, row["download_button"])
                v = http.get(self.base_url.rstrip("/") + "/" + self.viewer_path, gate=False,
                             headers={"Referer": page.url})
                m = self.viewer_pdf.search(v.text)
                if not m:
                    tried.append("button: viewer page has no PDF path")
                    return None
                url = self.base_url.rstrip("/") + "/" + m.group(0)
                r = http.get(url, gate=False)
                if r.content[:1024].lstrip().startswith(b"%PDF"):
                    item.context["resolved_url"] = url
                    return r.content
                tried.append(f"button: {url} -> HTTP {r.status_code}")
                return None
            n += 1
            if n > self.max_pages or len(page.rows) < 15:
                break
            page = sess.goto_page(page, n)
        tried.append("button: row not found again")
        return None
