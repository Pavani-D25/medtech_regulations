"""e-Gazette of India (egazette.gov.in): the ASP.NET WebForms "Search by Gazette Category" flow over plain HTTP.

Facts from step 1 (docs/live_check_results.md):
- Home -> __doPostBack('sgzt') -> SearchMenu.aspx -> btnCategory -> SearchCategory.aspx?id=N
- Postbacks must carry all hidden fields and a Referer header; otherwise the site answers with error.aspx.
- Category / Ministry dropdowns trigger postbacks that fill the next dropdowns.
- Result grid #gvGazetteList, 15 rows per page, pager __doPostBack('gvGazetteList','Page$N').

Every answer is classified as results / empty / error / expired, so an error page is never mistaken for
"0 results".
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from medtech.core.http import HttpClient

TOTAL_RE = re.compile(r"Total No\. of Gazettes\s*:\s*(\d+)")
FIELDS = ["UGID", "Ministry", "Department", "Office", "Subject", "metadata", "Category", "PartSection",
          "IssueDate", "PublishDate", "FileSize"]


class EGazetteError(RuntimeError):
    """The site returned an error page, an expired session or something we do not understand."""


@dataclass
class ResultPage:
    kind: str  # results | empty | error | expired | unknown
    url: str
    html: str
    total: int | None = None
    rows: list[dict] = field(default_factory=list)
    pages: list[int] = field(default_factory=list)  # pager numbers visible on this page
    has_more_link: bool = False  # the "..." pager link to further pages
    message: str | None = None


def hidden(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    return {i.get("name"): i.get("value", "") for i in soup.select("input[type=hidden]") if i.get("name")}


def parse_rows(soup: BeautifulSoup) -> list[dict]:
    out = []
    for tr in soup.select("#gvGazetteList tr"):
        if not tr.select_one("[id^=gvGazetteList_lbl_UGID_]"):
            continue
        row = {}
        for f in FIELDS:
            el = tr.select_one(f"[id^=gvGazetteList_lbl_{f}_]")
            row[f] = el.get_text(" ", strip=True) if el else None
        btn = tr.select_one("[id^=gvGazetteList_imgbtndownload_]")
        row["download_button"] = btn.get("name") if btn else None
        out.append(row)
    return out


def classify(url: str, html: str, expect_form: str) -> ResultPage:
    """Decide what kind of page this is. 'empty' needs an explicit no-records signal from the site."""
    low = url.lower()
    soup = BeautifulSoup(html, "lxml")
    if "error.aspx" in low:
        return ResultPage("error", url, html, message="site error page (error.aspx)")
    if expect_form.lower() not in low:
        return ResultPage("expired", url, html, message=f"left the search form (now at {url})")
    m = TOTAL_RE.search(html)
    rows = parse_rows(soup)
    pages = sorted({int(x) for x in re.findall(r"Page\$(\d+)", html)})
    more = bool(re.search(r"Page\$\d+'\)\"[^>]*>\.\.\.<", html)) or "...</a>" in html
    if m:
        total = int(m.group(1))
        if total == 0:
            return ResultPage("empty", url, html, total=0, message="site says Total No. of Gazettes : 0")
        if not rows:
            return ResultPage("unknown", url, html, total=total, message="total > 0 but no rows parsed")
        return ResultPage("results", url, html, total, rows, pages, more)
    alert = re.search(r"alert\(['\"]([^'\"]{0,200})", html)
    nores = re.search(r"(?i)(no record[s]? found|no data found|no gazette found|record not found)", html)
    if nores or (alert and re.search(r"(?i)no record|not found|no data", alert.group(1))):
        return ResultPage("empty", url, html, total=0, message=(nores or alert).group(0)[:200])
    if soup.select_one("#ddlGazetteCategory") is None:
        return ResultPage("unknown", url, html, message="search form not on page")
    return ResultPage("unknown", url, html, message="no result count, no rows and no 'No Gazette Found' message")


class EGazetteSession:
    def __init__(self, http: HttpClient, base_url: str):
        self.http = http
        self.base = base_url.rstrip("/") + "/"
        self.form_url: str | None = None
        self.form_html: str | None = None
        self.state: tuple | None = None  # (category, ministry) the form is currently set to

    def _post(self, url: str, data: dict, referer: str):
        return self.http.post(url, data=data, headers={"Referer": referer})

    def open_category_form(self) -> None:
        r = self.http.get(self.base)
        d = hidden(r.text)
        d.update(__EVENTTARGET="sgzt", __EVENTARGUMENT="")
        r = self._post(self.base, d, self.base)
        if "searchmenu" not in r.url.lower():
            raise EGazetteError(f"search menu not reached (at {r.url})")
        d = hidden(r.text)
        d["btnCategory"] = "Search by Gazette Category"
        r = self._post(self.base + "SearchMenu.aspx", d, self.base + "SearchMenu.aspx")
        if "searchcategory" not in r.url.lower():
            raise EGazetteError(f"category form not reached (at {r.url})")
        self.form_url, self.form_html, self.state = r.url, r.text, None

    def _select(self, category: str, ministry: str) -> None:
        if self.state == (category, ministry):
            return
        d = hidden(self.form_html)
        d.update(__EVENTTARGET="ddlGazetteCategory", __EVENTARGUMENT="", ddlGazetteCategory=category)
        r = self._post(self.form_url, d, self.form_url)
        self._check_form(r)
        d = hidden(r.text)
        d.update(__EVENTTARGET="ddlMinistry", __EVENTARGUMENT="", ddlGazetteCategory=category, ddlMinistry=ministry)
        r = self._post(self.form_url, d, self.form_url)
        self._check_form(r)
        self.form_html, self.state = r.text, (category, ministry)

    def _check_form(self, r) -> None:
        if "searchcategory" not in r.url.lower() or "error.aspx" in r.url.lower():
            raise EGazetteError(f"lost the search form (at {r.url})")

    def search(self, category: str, ministry: str, part: str, date_from: str, date_to: str) -> ResultPage:
        if self.form_url is None:
            self.open_category_form()
        self._select(category, ministry)
        d = hidden(self.form_html)
        d.update({"ddlGazetteCategory": category, "ddlMinistry": ministry, "ddlDepartment": "Select Department",
                  "ddlOffice": "Select Office", "ddlPartSection": part, "txtVolumeNo": "", "txtRefNo": "",
                  "txtDateFrom": date_from, "txtDateTo": date_to, "ImgSubmitDetails.x": "5", "ImgSubmitDetails.y": "5"})
        r = self._post(self.form_url, d, self.form_url)
        page = classify(r.url, r.text, "SearchCategory")
        if page.kind in ("results", "empty", "unknown") and "searchcategory" in r.url.lower():
            self.form_html = r.text  # the result page still holds the form: next search can start from here
        return page

    def goto_page(self, current: ResultPage, n: int) -> ResultPage:
        d = hidden(current.html)
        d.update(__EVENTTARGET="gvGazetteList", __EVENTARGUMENT=f"Page${n}")
        r = self._post(current.url, d, current.url)
        page = classify(r.url, r.text, "SearchCategory")
        if page.kind == "results":
            self.form_html = r.text
        return page

    def press_download(self, current: ResultPage, button_name: str):
        """Press a row's download button (an <input type=image>); returns the raw response."""
        d = hidden(current.html)
        d.update({f"{button_name}.x": "5", f"{button_name}.y": "5"})
        return self.http.post(current.url, data=d, headers={"Referer": current.url}, gate=False)
