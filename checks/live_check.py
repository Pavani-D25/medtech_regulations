"""Step 1 live checks for the India medical-device sources (e-Gazette, CDSCO).

Read-only probing of official public pages: robots.txt first, 1-2 s between requests, timeouts, up to 3 tries,
our own User-Agent, TLS verification always on. No login, no captcha handling. Each check runs on its own, so a
failing site does not stop the others. Results go to checks/live_check_results.json, sample files to samples/.

Run:  .venv\\Scripts\\python checks\\live_check.py
"""

from __future__ import annotations

import csv
import json
import random
import re
import ssl
import time
import traceback
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pymupdf
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
OUT = ROOT / "checks" / "live_check_results.json"
UA = "MedTechRegCollector/0.1 (regulatory research; live check)"
TIMEOUT = (20, 120)  # connect, read
TRIES = 3

EG = "https://egazette.gov.in/"
MOHFW = "27"  # ddlMinistry value of "Ministry of Health and Family Welfare" (read from the live form)
PART_3I, PART_3II = "8", "9"  # ddlPartSection values (read from the live form)
CDSCO_HUB = "https://cdsco.gov.in/opencms/opencms/en/Medical-Device-Diagnostics/Medical-Device-Diagnostics/"
CDSCO_HUB_HI = "https://cdsco.gov.in/opencms/opencms/hi/Medical-Device/Medical-Device-Diagnostics/"
CDSCO_GAZ = "https://www.cdsco.gov.in/opencms/opencms/en/Notifications/Gazette-Notifications/"
CDSCO_MDR = "https://cdsco.gov.in/opencms/opencms/en/Acts-and-rules/Medical-Devices-Rules/"
MERGED = (
    "https://www.cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/"
    "MDmergeclassification15oct25.pdf"
)
MERGED_OLD = (
    "https://www.cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/"
    "MD%20final%20classification%20list%20merged.pdf"
)

NUM_PATTERNS = [  # loose on purpose: we want to see every spelling the sources use
    r"G\.?\s?S\.?\s?R\.?\s*\d+\s*\(\s*E\s*\)",
    r"S\.?\s?O\.?\s*\d+\s*\(\s*E\s*\)",
    r"GSR\s*\d+\s*E\b",
]
CAPTCHA = re.compile(r"captcha", re.I)


# ---------------------------------------------------------------- polite HTTP


class Polite:
    """One requests session with pacing, retries and a robots.txt gate per host."""

    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.last = 0.0
        self.robots: dict[str, list[str]] = {}  # host -> disallowed path prefixes for our UA / *
        self.log: list[str] = []

    def use_os_trust_store(self) -> None:
        """Verify certificates against the OS store (fills in intermediates a server fails to send)."""
        import truststore
        from requests.adapters import HTTPAdapter

        ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

        class _Adapter(HTTPAdapter):
            def init_poolmanager(self, *a, **kw):
                kw["ssl_context"] = ctx
                return super().init_poolmanager(*a, **kw)

        self.s.mount("https://", _Adapter())

    def _pace(self) -> None:
        wait = self.last + random.uniform(1.0, 2.0) - time.time()
        if wait > 0:
            time.sleep(wait)
        self.last = time.time()

    def load_robots(self, base: str) -> dict:
        host = urlparse(base).netloc
        url = f"{urlparse(base).scheme}://{host}/robots.txt"
        r = self.request("GET", url, check_robots=False)
        info = {"url": url, "status": r.status_code, "content_type": r.headers.get("Content-Type")}
        rules: list[str] = []
        text = r.text if r.status_code == 200 and "text/plain" in (r.headers.get("Content-Type") or "") else ""
        if text:
            applies = False
            for line in text.splitlines():
                k, _, v = line.partition(":")
                k, v = k.strip().lower(), v.strip()
                if k == "user-agent":
                    applies = v == "*" or v.lower().startswith("medtechregcollector")
                elif k == "disallow" and applies and v:
                    rules.append(v)
            info["body"] = text[:2000]
        info["disallow"] = rules
        info["meaning"] = (
            "no robots.txt published (HTTP %s): no path is disallowed" % r.status_code if not text else
            ("disallows: " + ", ".join(rules) if rules else "robots.txt present, nothing disallowed for us")
        )
        self.robots[host] = rules
        return info

    def allowed(self, url: str) -> bool:
        p = urlparse(url)
        rules = self.robots.get(p.netloc)
        if rules is None:
            raise RuntimeError(f"robots.txt not loaded for {p.netloc}")
        return not any(p.path.startswith(rule) for rule in rules)

    def request(self, method: str, url: str, check_robots: bool = True, **kw) -> requests.Response:
        if check_robots and not self.allowed(url):
            raise PermissionError(f"robots.txt disallows {url}; not fetched")
        kw.setdefault("timeout", TIMEOUT)
        err: Exception | None = None
        for attempt in range(1, TRIES + 1):
            self._pace()
            t = time.time()
            try:
                r = self.s.request(method, url, **kw)
                if "charset" not in (r.headers.get("Content-Type") or "").lower():
                    r.encoding = "utf-8"  # CDSCO/e-Gazette pages are UTF-8 but some headers omit the charset
                r.elapsed_s = round(time.time() - t, 2)  # type: ignore[attr-defined]
                self.log.append(f"{method} {url} -> {r.status_code} in {r.elapsed_s}s (try {attempt})")
                if r.status_code in (429, 500, 502, 503, 504) and attempt < TRIES:
                    time.sleep(2 * attempt)
                    continue
                return r
            except requests.exceptions.SSLError:
                raise  # never retried or bypassed: reported as a TLS failure
            except requests.RequestException as e:
                err = e
                self.log.append(f"{method} {url} -> {type(e).__name__} (try {attempt})")
                time.sleep(2 * attempt)
        raise err  # type: ignore[misc]

    def get(self, url: str, **kw) -> requests.Response:
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw) -> requests.Response:
        return self.request("POST", url, **kw)


def tls_probe(url: str) -> dict:
    """Verify the certificate with the certifi bundle that requests ships; if that fails, with the Windows store."""
    out: dict = {}
    try:
        requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
        out["certifi"] = "OK"
    except requests.exceptions.SSLError as e:
        out["certifi"] = f"FAILED: {str(e)[:220]}"
    time.sleep(1.5)
    try:
        import truststore

        ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        import urllib.request

        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), context=ctx, timeout=60) as r:
            out["os_trust_store"] = f"OK (HTTP {r.status})"
    except Exception as e:  # noqa: BLE001
        out["os_trust_store"] = f"FAILED: {type(e).__name__}: {str(e)[:200]}"
    return out


def hidden(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    return {i.get("name"): i.get("value", "") for i in soup.select("input[type=hidden]") if i.get("name")}


def pdf_info(data: bytes) -> dict:
    if data[:4] != b"%PDF":
        return {"is_pdf": False, "head": data[:60].decode("latin-1")}
    doc = pymupdf.open(stream=data, filetype="pdf")
    chars = [len(p.get_text().strip()) for p in doc]
    return {
        "is_pdf": True,
        "opens": True,
        "pages": doc.page_count,
        "pages_with_text": sum(c > 50 for c in chars),
        "text_chars": sum(chars),
        "producer": doc.metadata.get("producer"),
    }


def pdf_text(data: bytes) -> str:
    return re.sub(r"\s+", " ", " ".join(p.get_text() for p in pymupdf.open(stream=data, filetype="pdf")))


def numbers_in(text: str) -> list[str]:
    seen: list[str] = []
    for pat in NUM_PATTERNS:
        for m in re.finditer(pat, text):
            v = re.sub(r"\s+", " ", m.group(0)).strip()
            if v not in seen:
                seen.append(v)
    return seen


def save(source: str, name: str, data: bytes | str) -> str:
    d = SAMPLES / source
    d.mkdir(parents=True, exist_ok=True)
    p = d / re.sub(r"[^\w.\-]+", "_", name)[:120]
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return str(p.relative_to(ROOT))


def run(name: str, fn, results: dict) -> None:
    print(f"\n=== {name}")
    try:
        results[name] = fn()
        results[name].setdefault("error", None)
    except Exception as e:  # noqa: BLE001  one failing site must not stop the others
        results[name] = {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}
        print("  FAILED:", results[name]["error"])


# ---------------------------------------------------------------- A. e-Gazette


def eg_rows(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for i, tr in enumerate(soup.select("#gvGazetteList tr")):
        if not tr.select_one("[id^=gvGazetteList_lbl_UGID_]"):
            continue
        cell = lambda n: (tr.select_one(f"[id^=gvGazetteList_lbl_{n}_]") or BeautifulSoup("", "lxml")).get_text(" ", strip=True)  # noqa: E731
        out.append({k: cell(k) for k in
                    ["UGID", "Ministry", "Department", "Subject", "Category", "PartSection", "IssueDate",
                     "PublishDate", "FileSize"]})
    return out


def eg_pdf_url(ugid: str) -> str | None:
    """Old-scraper hint: 'CG-DL-E-21082026-275637' -> WriteReadData/2026/275637.pdf."""
    m = re.search(r"(\d{2})(\d{2})(\d{4})\s*[-–]\s*(\d{5,7})$", ugid)
    return f"{EG}WriteReadData/{m.group(3)}/{m.group(4)}.pdf" if m else None


def eg_open_search(h: Polite, button: str, label: str) -> requests.Response:
    r = h.get(EG)
    d = hidden(r.text)
    d.update(__EVENTTARGET="sgzt", __EVENTARGUMENT="")
    r = h.post(EG, data=d, headers={"Referer": EG})
    d = hidden(r.text)
    d[button] = label
    return h.post(EG + "SearchMenu.aspx", data=d, headers={"Referer": EG + "SearchMenu.aspx"})


def eg_category_search(h: Polite, part: str, date_from: str, date_to: str) -> tuple[requests.Response, str]:
    r = eg_open_search(h, "btnCategory", "Search by Gazette Category")
    u = r.url
    d = hidden(r.text)
    d.update(__EVENTTARGET="ddlGazetteCategory", __EVENTARGUMENT="", ddlGazetteCategory="Extra Ordinary")
    r = h.post(u, data=d, headers={"Referer": u})
    d = hidden(r.text)
    d.update(__EVENTTARGET="ddlMinistry", __EVENTARGUMENT="", ddlGazetteCategory="Extra Ordinary", ddlMinistry=MOHFW)
    r = h.post(u, data=d, headers={"Referer": u})
    d = hidden(r.text)
    d.update({"ddlGazetteCategory": "Extra Ordinary", "ddlMinistry": MOHFW, "ddlDepartment": "Select Department",
              "ddlOffice": "Select Office", "ddlPartSection": part, "txtVolumeNo": "", "txtRefNo": "",
              "txtDateFrom": date_from, "txtDateTo": date_to, "ImgSubmitDetails.x": "5", "ImgSubmitDetails.y": "5"})
    return h.post(u, data=d, headers={"Referer": u}), u


def check_egazette() -> dict:
    h = Polite()
    res: dict = {"tls": tls_probe(EG)}
    if res["tls"]["certifi"] != "OK":
        h.use_os_trust_store()  # verification stays on, using the Windows certificate store
        res["tls"]["used"] = "Windows trust store (truststore) for this host only; verification on"
    res["robots"] = h.load_robots(EG)
    t = time.time()
    r = h.get(EG)
    res["home"] = {"status": r.status_code, "seconds": round(time.time() - t, 2), "bytes": len(r.content),
                   "viewstate": "__VIEWSTATE" in r.text, "eventvalidation": "__EVENTVALIDATION" in r.text,
                   "captcha": bool(CAPTCHA.search(r.text)),
                   "session_id_in_url": "(S(" in r.url,
                   "cookies": sorted(h.s.cookies.get_dict())}
    print("  home", res["home"])

    # direct GET of the search page (old hint: pages only work through the browser flow)
    r = h.get(EG + "SearchMenu.aspx")
    res["direct_get_searchmenu"] = {"final_url": r.url}

    # postback without Referer (seen during exploration to land on error.aspx)
    h2 = Polite()
    h2.robots = h.robots
    if res["tls"]["certifi"] != "OK":
        h2.use_os_trust_store()
    r = h2.get(EG)
    d = hidden(r.text)
    d.update(__EVENTTARGET="sgzt", __EVENTARGUMENT="")
    r = h2.post(EG, data=d, headers={"Referer": EG})
    d = hidden(r.text)
    d["btnMinistry"] = "Search by Ministry"
    r = h2.post(EG + "SearchMenu.aspx", data=d)
    res["postback_without_referer"] = {"final_url": r.url}

    # 1. Search by Ministry (old-scraper flow), month/year
    r = eg_open_search(h, "btnMinistry", "Search by Ministry")
    u = r.url
    soup = BeautifulSoup(r.text, "lxml")
    form = {
        "url": u,
        "captcha": bool(CAPTCHA.search(r.text)),
        "fields": [e.get("id") for e in soup.select("select,input") if e.get("type") != "hidden" and e.get("id")],
        "ministry_options_health": [o.get_text(strip=True) for o in soup.select("#ddlMinistry option")
                                    if re.search("health", o.get_text(), re.I)],
        "mohfw_value": next((o.get("value") for o in soup.select("#ddlMinistry option")
                             if o.get_text(strip=True) == "Ministry of Health and Family Welfare"), None),
        "radio": [lab.get_text(strip=True) for lab in soup.select("label[for^=rdb_Option]")],
    }
    d = hidden(r.text)
    d.update({"ddlMinistry": MOHFW, "ddlmonth": "8", "ddlyear": "2026", "rdb_Option": "0",
              "ImgSubmitDetails.x": "10", "ImgSubmitDetails.y": "10"})
    t = time.time()
    r = h.post(u, data=d, headers={"Referer": u})
    rows_aug = eg_rows(r.text)
    form["aug2026"] = {"seconds": round(time.time() - t, 2),
                       "total_label": (re.findall(r"Total No\. of Gazettes : \d+", r.text) or [None])[0],
                       "rows": len(rows_aug), "pager": bool(re.search(r"Page\$\d", r.text)),
                       "captcha": bool(CAPTCHA.search(r.text))}
    res["search_by_ministry"] = form
    res["sample_files"] = [save("egazette", "search_ministry_MoHFW_2026-08.html", r.text)]
    print("  ministry search Aug 2026:", form["aug2026"])

    # 2. Search by Gazette Category: ministry + Part II Sec 3(i) / 3(ii) + date range
    cat: dict = {}
    for part, label in [(PART_3I, "Part II-Section 3-Sub-Section (i)"), (PART_3II, "Part II-Section 3-Sub-Section (ii)")]:
        r, cu = eg_category_search(h, part, "01-Aug-2026", "31-Aug-2026")
        rows = eg_rows(r.text)
        cat[label] = {"url": cu, "rows": len(rows),
                      "total_label": (re.findall(r"Total No\. of Gazettes : \d+", r.text) or [None])[0],
                      "all_rows_in_that_part": all(x["PartSection"] == label for x in rows),
                      "all_mohfw": all(x["Ministry"] == "Ministry of Health and Family Welfare" for x in rows),
                      "ugids": [x["UGID"] for x in rows]}
        print("  category search", label, cat[label]["rows"])
    res["search_by_category_part_date"] = cat

    # 3. Pagination: a wide window so the grid has more than one page
    r, cu = eg_category_search(h, PART_3I, "01-Jan-2025", "31-Dec-2025")
    p1 = eg_rows(r.text)
    pages = sorted({int(x) for x in re.findall(r"Page\$(\d+)", r.text)})
    pag = {"window": "MoHFW, 3(i), 2025", "total_label": (re.findall(r"Total No\. of Gazettes : \d+", r.text) or [None])[0],
           "rows_page1": len(p1), "pager_links": pages[:15]}
    if pages:
        d = hidden(r.text)
        d.update(__EVENTTARGET="gvGazetteList", __EVENTARGUMENT="Page$2")
        r2 = h.post(cu, data=d, headers={"Referer": cu})
        p2 = eg_rows(r2.text)
        pag["page2_rows"] = len(p2)
        pag["page2_differs"] = bool(p2) and (p2[0]["UGID"] != p1[0]["UGID"])
        pag["page2_works_with_plain_http"] = pag["page2_differs"]
    res["pagination"] = pag
    print("  pagination", pag)

    # 4. PROOF: G.S.R. 743(E) / 744(E) dated 14 Aug 2026
    proof = []
    finals: dict[str, str] = {}
    for x in rows_aug:
        if not re.search(r"Medical Device", x["Subject"], re.I):
            continue
        url = eg_pdf_url(x["UGID"])
        rp = h.get(url)
        info = pdf_info(rp.content) | {"ugid": x["UGID"], "listing_subject": x["Subject"],
                                        "listing_issue_date": x["IssueDate"], "listing_publish_date": x["PublishDate"],
                                        "listing_part": x["PartSection"], "pdf_url": url, "http": rp.status_code}
        if info.get("is_pdf"):
            txt = pdf_text(rp.content)
            gsr = re.search(r"G\.S\.R\.\s*(\d+)\s*\(E\)\.", txt)
            info.update({
                "gsr_in_text": f"G.S.R. {gsr.group(1)}(E)" if gsr else None,
                "date_in_text": (re.search(r"New Delhi,?\s*the\s*(\d+\w*\s+\w+,?\s*20\d\d)", txt) or [None, None])[1],
                "ministry_in_text": (re.search(r"MINISTRY OF [A-Z ]+?(?= \(| NOTIFICATION)", txt) or [None])[0],
                "short_title": (re.search(r"Medical Devices \(\w+ Amendment\) Rules, 20\d\d", txt) or [None])[0],
                "draft_referenced": list(m.groups()) if (m := re.search(r"vide number (G\.S\.R\.\s*\d+\(E\)), dated the ([^,]+)", txt)) else None,
                "numbers_seen": numbers_in(txt),
            })
            info["sample"] = save("egazette", f"{info['gsr_in_text'] or x['UGID']}_{x['UGID']}.pdf".replace(" ", ""), rp.content)
            finals[info["gsr_in_text"] or x["UGID"]] = txt
        proof.append(info)
        print("  proof", {k: info.get(k) for k in ("ugid", "gsr_in_text", "date_in_text", "ministry_in_text", "short_title")})
    res["proof_743_744"] = proof

    # 5. Draft G.S.R. 270(E), April 2026, and which final it matches
    r = eg_open_search(h, "btnMinistry", "Search by Ministry")
    u = r.url
    d = hidden(r.text)
    d.update({"ddlMinistry": MOHFW, "ddlmonth": "4", "ddlyear": "2026", "rdb_Option": "0",
              "ImgSubmitDetails.x": "10", "ImgSubmitDetails.y": "10"})
    r = h.post(u, data=d, headers={"Referer": u})
    drafts = []
    keys = ["steril", "Ninth Schedule", "Certificate of Registration", "rule 44", "rule 63", "European Union",
            "Quality Management System", "rule 19J"]
    for x in eg_rows(r.text):
        if not re.search(r"Medical Device", x["Subject"], re.I):
            continue
        url = eg_pdf_url(x["UGID"])
        rp = h.get(url)
        info = pdf_info(rp.content) | {"ugid": x["UGID"], "listing_subject": x["Subject"], "pdf_url": url}
        if info.get("is_pdf"):
            txt = pdf_text(rp.content)
            g = re.search(r"G\.S\.R\.\s*(\d+)\s*\(E\)\.", txt)
            info["gsr_in_text"] = f"G.S.R. {g.group(1)}(E)" if g else None
            info["date_in_text"] = (re.search(r"New Delhi,?\s*the\s*(\d+\w*\s+\w+,?\s*20\d\d)", txt) or [None, None])[1]
            info["is_draft"] = bool(re.search(r"following draft of certain rules", txt))
            info["keywords"] = {k: len(re.findall(re.escape(k), txt, re.I)) for k in keys}
            info["numbers_seen"] = numbers_in(txt)
            info["sample"] = save("egazette", f"draft_{info['gsr_in_text'] or x['UGID']}_{x['UGID']}.pdf".replace(" ", ""), rp.content)
        drafts.append(info)
        print("  draft", {k: info.get(k) for k in ("ugid", "gsr_in_text", "date_in_text", "is_draft")})
    match = {}
    for f in proof:
        if f.get("gsr_in_text"):
            kw = {k: len(re.findall(re.escape(k), finals[f["gsr_in_text"]], re.I)) for k in keys}
            match[f["gsr_in_text"]] = {"keywords": kw, "draft_cited_in_preamble": f.get("draft_referenced")}
    res["draft_270"] = {"drafts_found": drafts, "finals_keywords": match}
    res["requests"] = len(h.log)
    return res


# ---------------------------------------------------------------- B. CDSCO device hub


def cdsco_pdf(h: Polite, url: str) -> tuple[requests.Response, dict]:
    """Listing links go to download_file_division.jsp, which answers with a small HTML page whose <iframe src>
    is the real file under /opencms/resources/UploadCDSCOWeb/...; follow that one hop."""
    r = h.get(url)
    hop = {"listing_link": url, "listing_link_content_type": r.headers.get("Content-Type")}
    if r.content[:4] != b"%PDF":
        m = re.search(r"<iframe[^>]+src=['\"]([^'\"]+)", r.text, re.I)
        if m:
            hop["iframe_src"] = urljoin(url, m.group(1))
            r = h.get(hop["iframe_src"])
    hop["file_url"] = r.url
    return r, hop


def parse_cdsco_date(s: str):
    for fmt in ("%Y-%b-%d", "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s.strip(), fmt).date()
        except ValueError:
            pass
    return None


def cdsco_table(table) -> dict:
    trs = table.select("tr")
    header = [c.get_text(" ", strip=True) for c in trs[0].select("th,td")]
    rows = []
    for tr in trs[1:]:
        tds = tr.select("td")
        if not tds:
            continue
        a = tr.select_one("a[href]")
        rows.append({"cells": [c.get_text(" ", strip=True) for c in tds], "href": a.get("href") if a else None})
    di = header.index("Release Date") if "Release Date" in header else None
    dates = [parse_cdsco_date(r["cells"][di]) for r in rows if di is not None and len(r["cells"]) > di]
    good = [x for x in dates if x]
    return {"columns": header, "rows": rows, "row_count": len(rows),
            "newest_date": max(good).isoformat() if good else None,
            "oldest_date": min(good).isoformat() if good else None,
            "unparsed_dates": len(dates) - len(good),
            "date_formats": sorted({re.sub(r"\d", "9", r["cells"][di]) for r in rows if di is not None})[:5]}


def check_cdsco_hub() -> dict:
    h = Polite()
    res: dict = {"robots": h.load_robots(CDSCO_HUB), "tls": tls_probe(CDSCO_HUB)}
    res["robots_www"] = h.load_robots("https://www.cdsco.gov.in/")
    t = time.time()
    r = h.get(CDSCO_HUB)
    res["hub"] = {"url": CDSCO_HUB, "final_url": r.url, "status": r.status_code, "seconds": round(time.time() - t, 2),
                  "bytes": len(r.content), "captcha": bool(CAPTCHA.search(r.text))}
    hub_files = [save("cdsco_hub", "hub_page.html", r.text)]
    soup = BeautifulSoup(r.text, "lxml")
    tabs = {b.get("data-bs-target", "").lstrip("#"): b.get_text(" ", strip=True) for b in soup.select("button[data-bs-target^='#tab']")}
    dt = re.findall(r"\$\('#(example\d*)'\)\.DataTable\(", r.text)
    sections = []
    for pane in soup.select("div.tab-pane"):
        table = pane.select_one("table")
        if not table:
            continue
        info = cdsco_table(table)
        info["tab"] = tabs.get(pane.get("id"), pane.get("id"))
        info["pane_id"] = pane.get("id")
        info["live_url"] = f"{CDSCO_HUB}  (tab '{info['tab']}', #{pane.get('id')})"
        info["pagination"] = ("client-side DataTables over rows already in the HTML; no server paging"
                              if table.get("id") in dt else "no DataTables init found; all rows in the HTML")
        first = next((x for x in info["rows"] if x["href"]), None)
        info["first_row"] = first["cells"] if first else None
        info["link_style"] = sorted({re.sub(r"=[^&]*$", "=…", urlparse(x["href"]).path + ("?" + urlparse(x["href"]).query if urlparse(x["href"]).query else "")) for x in info["rows"] if x["href"]})[:3]
        info["numbers_in_titles"] = numbers_in(" ".join(x["cells"][1] for x in info["rows"] if len(x["cells"]) > 1))[:15]
        if first:
            url = urljoin(CDSCO_HUB, first["href"])
            rp, hop = cdsco_pdf(h, url)
            pi = pdf_info(rp.content) | hop
            pi.update({"http": rp.status_code,
                       "content_type": rp.headers.get("Content-Type"),
                       "content_disposition": rp.headers.get("Content-Disposition")})
            if pi.get("is_pdf"):
                pi["sample"] = save("cdsco_hub", f"{info['tab']}_{first['cells'][1][:60]}.pdf", rp.content)
            info["proof_pdf"] = pi
        info.pop("rows")
        sections.append(info)
        print("  tab", info["tab"], info["row_count"], info["newest_date"], (info.get("proof_pdf") or {}).get("is_pdf"))
    res["sections"] = sections
    res["documented_sections_found"] = {
        name: any(name.lower() in s["tab"].lower() for s in sections)
        for name in ["Regulatory services", "Medical Device Alerts", "Guidance", "Notices & circulars", "Gazette notifications"]
    }
    res["accordion"] = [
        {"title": a.get_text(" ", strip=True), "links": len(soup.select_one(a.get("href")).select("a[href]"))
         if a.get("href", "").startswith("#collapse") and soup.select_one(a.get("href")) else None}
        for a in soup.select("a[href^='#collapse']")
    ]
    # host variants and the Hindi mirror path given in docs/
    r = h.get(CDSCO_HUB.replace("://cdsco", "://www.cdsco"))
    res["www_host"] = {"status": r.status_code, "same_length": len(r.content) == res["hub"]["bytes"]}
    r = h.get(CDSCO_HUB_HI)
    res["hindi_mirror_doc_url"] = {"url": CDSCO_HUB_HI, "status": r.status_code, "final_url": r.url}
    r = h.get(CDSCO_MDR)
    res["mdr_page"] = {"url": CDSCO_MDR, "status": r.status_code}
    res["sample_files"] = hub_files
    res["requests"] = len(h.log)
    return res


# ---------------------------------------------------------------- C. CDSCO Gazette Notifications


def check_cdsco_gazette() -> dict:
    h = Polite()
    res: dict = {"robots": h.load_robots(CDSCO_GAZ)}
    t = time.time()
    r = h.get(CDSCO_GAZ)
    res["page"] = {"url": CDSCO_GAZ, "status": r.status_code, "seconds": round(time.time() - t, 2)}
    files = [save("cdsco_gazette", "gazette_notifications_page.html", r.text)]
    soup = BeautifulSoup(r.text, "lxml")
    table = soup.select_one("table")
    info = cdsco_table(table)
    rows = info.pop("rows")
    res.update({k: info[k] for k in ("columns", "row_count", "newest_date", "oldest_date", "unparsed_dates", "date_formats")})
    newest = rows[0]
    res["newest_item"] = {"title": newest["cells"][1], "release_date": newest["cells"][2], "size": newest["cells"][-1]}
    res["newer_than_june_2023"] = (res["newest_date"] or "") > "2023-06-30"
    titles = [x["cells"][1] for x in rows]
    res["first_5_titles"] = titles[:5]
    res["rows_mentioning"] = {k: [t_ for t_ in titles if re.search(k, t_)] for k in
                              [r"743\s*\(E\)", r"744\s*\(E\)", r"\b270\s*\(E\)", r"\b269\s*\(E\)", r"409\s*\(E\)"]}
    res["title_starts_with_yyyy.mm.dd"] = sum(bool(re.match(r"\d{4}\.\d{2}\.\d{2}", t_)) for t_ in titles)
    res["titles_with_Draft"] = sum("draft" in t_.lower() for t_ in titles)
    res["numbers_in_titles"] = numbers_in(" ".join(titles))
    rp, hop = cdsco_pdf(h, urljoin(CDSCO_GAZ, newest["href"]))
    pi = pdf_info(rp.content) | hop
    if pi.get("is_pdf"):
        pi["sample"] = save("cdsco_gazette", f"newest_{newest['cells'][1][:60]}.pdf", rp.content)
        pi["numbers_seen"] = numbers_in(pdf_text(rp.content))[:5]
    res["newest_pdf"] = pi
    hit = next((x for x in rows if re.search(r"743\s*\(E\)", x["cells"][1])), None)
    if hit:
        rp, hop = cdsco_pdf(h, urljoin(CDSCO_GAZ, hit["href"]))
        pi = pdf_info(rp.content) | hop
        if pi.get("is_pdf"):
            pi["sample"] = save("cdsco_gazette", f"{hit['cells'][1][:60]}.pdf", rp.content)
        res["gsr_743_copy"] = {"title": hit["cells"][1], "date": hit["cells"][2]} | pi
    res["sample_files"] = files
    print("  rows", res["row_count"], "newest", res["newest_item"])
    return res


# ---------------------------------------------------------------- D. classification list


def classification_rows(doc, limit: int = 10) -> tuple[list[dict], int | None]:
    """First rows of the first text table: Sr No, device name, intended use, risk class."""
    for pno, page in enumerate(doc):
        if len(page.get_text().strip()) < 50:
            continue
        out = []
        for tab in page.find_tables().tables:
            for row in tab.extract():
                cells = [re.sub(r"\s+", " ", c or "").strip() for c in row]
                cells = [c for c in cells if c != ""]
                if len(cells) >= 4 and cells[0].isdigit():
                    out.append({"sr_no": cells[0], "device_name": cells[1], "intended_use": " ".join(cells[2:-1]),
                                "risk_class": cells[-1]})
                if len(out) == limit:
                    return out, pno + 1
        if out:
            return out, pno + 1
    return [], None


def check_classification() -> dict:
    h = Polite()
    res: dict = {"robots": h.load_robots(MERGED)}
    t = time.time()
    r = h.get(MERGED)
    res["download"] = {"url": MERGED, "status": r.status_code, "seconds": round(time.time() - t, 2),
                       "bytes": len(r.content), "content_type": r.headers.get("Content-Type")}
    if r.content[:4] != b"%PDF":
        res["error"] = "not a PDF"
        return res
    res["pdf"] = pdf_info(r.content)
    files = [save("cdsco_classification", "MDmergeclassification15oct25.pdf", r.content)]
    doc = pymupdf.open(stream=r.content, filetype="pdf")
    res["pdf"]["metadata_title"] = doc.metadata.get("title")
    res["pdf"]["creation_date"] = doc.metadata.get("creationDate")
    flags = [len(p.get_text().strip()) > 50 for p in doc]
    res["pdf"]["image_only_pages"] = [i + 1 for i, f in enumerate(flags) if not f]
    res["pdf"]["first_text_page"] = flags.index(True) + 1 if any(flags) else None
    rows, page = classification_rows(doc)
    res["first_10_rows"] = rows
    res["first_10_rows_page"] = page
    if rows:
        p = SAMPLES / "cdsco_classification" / "first_10_rows.csv"
        with p.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        files.append(str(p.relative_to(ROOT)))
    r = h.get(MERGED_OLD)
    res["older_merged_url_from_docs"] = {"url": MERGED_OLD, "status": r.status_code, "is_pdf": r.content[:4] == b"%PDF",
                                         "bytes": len(r.content)}
    res["sample_files"] = files
    print("  pages", res["pdf"]["pages"], "text pages", res["pdf"]["pages_with_text"], "rows", len(rows))
    return res


def main() -> None:
    results: dict = {"run_at": datetime.now().isoformat(timespec="seconds"), "user_agent": UA}
    run("A_egazette", check_egazette, results)
    run("B_cdsco_hub", check_cdsco_hub, results)
    run("C_cdsco_gazette", check_cdsco_gazette, results)
    run("D_cdsco_classification", check_classification, results)
    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print("\nwrote", OUT.relative_to(ROOT))
    for k, v in results.items():
        if isinstance(v, dict):
            print(f"  {k}: {'FAILED - ' + v['error'] if v.get('error') else 'ran'}")


if __name__ == "__main__":
    main()
