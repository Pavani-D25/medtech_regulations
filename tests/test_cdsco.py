"""CDSCO scrapers against a fake server replaying pages saved from cdsco.gov.in (tests/fixtures/cdsco/).
Files are generated; nothing touches the live site."""

from __future__ import annotations

import base64
import io
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote

import pytest
from bs4 import BeautifulSoup
from sqlalchemy import select

from medtech.core.http import HttpClient, HttpConfig
from medtech.core.pipeline import Pipeline
from medtech.db.models import Document, DocumentFile, File, SourceItem
from medtech.sources.base import BaseSource, ListedItem
from medtech.sources.india.cdsco import CdscoGazetteSource, CdscoHubSource
from tests.fake_server import FakeServer
from tests.helpers import make_pdf

FIX = Path(__file__).parent / "fixtures" / "cdsco"
FAST = HttpConfig(min_delay=0, max_delay=0, retries=1, backoff_base=0.01, backoff_max=0.02, read_timeout=5)
BODY = " The Drugs Controller General (India) informs all stakeholders as follows. " * 5


def cfg_for(india_cfg, key, srv, path):
    return {**next(s for s in india_cfg["sources"] if s["key"] == key), "base_url": srv.url + path}


class FakeCdsco:
    """Serves the saved listing pages; every download_file_division.jsp answers like the real site (an <iframe>
    page) and every file path answers with a generated file (or the bytes set in self.files)."""

    HUB = "/opencms/opencms/en/Medical-Device-Diagnostics/Medical-Device-Diagnostics/"
    GAZ = "/opencms/opencms/en/Notifications/Gazette-Notifications/"

    def __init__(self, srv: FakeServer):
        self.files: dict[str, bytes] = {}  # num_id -> file bytes
        self.names: dict[str, str] = {}  # num_id -> file name in the iframe
        srv.routes[self.HUB] = lambda n: (200, {"Content-Type": "text/html"}, (FIX / "hub.html").read_bytes())
        srv.routes[self.GAZ] = lambda n: (200, {"Content-Type": "text/html"}, (FIX / "gazette_page.html").read_bytes())
        srv.default = self.default

    def default(self, path: str, n: int):
        if "download_file_division.jsp" in path:
            nid = base64.b64decode(unquote(path.split("num_id=")[1])).decode()
            name = self.names.get(nid, f"notice {nid}.pdf")
            return 200, {"Content-Type": "text/html;charset=UTF-8"}, (
                f"<iframe src='/opencms/resources/UploadCDSCOWeb/2018/UploadFiles/{name}' width='100%'></iframe>"
            ).encode()
        if "/UploadCDSCOWeb/" in path:
            name = unquote(path.rsplit("/", 1)[-1])
            nid = next((k for k, v in self.names.items() if v == name), re.sub(r"\D", "", name))
            data = self.files.get(nid) or make_pdf(f"Dated: 15.09.2025\nNotice {nid}." + BODY)
            return 200, {"Content-Type": "application/octet-stream"}, data
        if "/opencms/" in path and re.search(r"\.(pdf|docx?|xlsx?)$", path, re.I):  # side-list direct links
            return 200, {"Content-Type": "application/pdf"}, make_pdf(f"Guideline {path}." + BODY)
        return 404, {}, b"not found"


def table_counts(html: Path) -> dict[str, int]:
    soup = BeautifulSoup(html.read_bytes(), "lxml")
    tabs = {b.get("data-bs-target", "").lstrip("#"): b.get_text(" ", strip=True)
            for b in soup.select("button[data-bs-target^='#tab']")}
    return {tabs[p.get("id")]: len([tr for tr in p.select("table tr")[1:] if len(tr.select("td")) >= 3])
            for p in soup.select("div.tab-pane") if p.get("id") in tabs and p.select_one("table")}


def test_canonical_host_and_num_id(india_cfg):
    src = CdscoHubSource(india_cfg, next(s for s in india_cfg["sources"] if s["key"] == "cdsco_hub"))
    assert src.canonical("http://www.cdsco.gov.in/a/b.pdf?x=1") == "https://cdsco.gov.in/a/b.pdf?x=1"
    assert src.canonical("https://cdsco.gov.in/a") == "https://cdsco.gov.in/a"
    assert src.num_id("/x/download_file_division.jsp?num_id=MTQ1MTM=") == "14513"


def test_hub_lists_every_tab_and_side_list(india_cfg):
    with FakeServer() as srv:
        FakeCdsco(srv)
        src = CdscoHubSource(india_cfg, cfg_for(india_cfg, "cdsco_hub", srv, FakeCdsco.HUB), HttpClient(FAST))
        items = list(src.list_items())
    expected = table_counts(FIX / "hub.html")
    for tab in ("Alerts", "News", "Public Notices", "Gazette Notifications"):
        assert src.listing_counts[tab] == expected[tab]
    for side in ("Processes", "Guideline", "Approved Data"):
        assert side in src.listing_counts
    keys = [i.source_key for i in items]
    assert len(keys) == len(set(keys))  # a file listed twice is one item
    listed = sum(src.listing_counts.values())
    multi = sum(len(i.raw["sections"]) - 1 for i in items)
    assert len(items) + multi == listed
    assert all(i.raw_title for i in items) and all(i.url.startswith(srv.url) for i in items)


def test_gazette_page_lists_all_rows(india_cfg):
    with FakeServer() as srv:
        FakeCdsco(srv)
        src = CdscoGazetteSource(india_cfg, cfg_for(india_cfg, "cdsco_gazette", srv, FakeCdsco.GAZ), HttpClient(FAST))
        items = list(src.list_items())
    rows = len(BeautifulSoup((FIX / "gazette_page.html").read_bytes(), "lxml").select("table tr")) - 1
    assert src.listing_counts["Gazette Notifications page"] == rows
    assert len(items) <= rows and len({i.source_key for i in items}) == len(items)
    assert any(re.match(r"\d{4}\.\d{2}\.\d{2}", i.raw_title) for i in items)


def test_hub_items_through_pipeline(sessions, store, india_cfg):
    with FakeServer() as srv:
        fake = FakeCdsco(srv)
        src = CdscoHubSource(india_cfg, cfg_for(india_cfg, "cdsco_hub", srv, FakeCdsco.HUB), HttpClient(FAST),
                             {"limit_per_section": 2})
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "success", r
    with sessions() as s:
        items = s.scalars(select(SourceItem)).all()
        assert len(items) == r.counts["items_found"] and all(i.download_status == "ok" for i in items)
        alert = s.scalar(select(Document).join(SourceItem, SourceItem.document_id == Document.id)
                         .where(SourceItem.raw["section"].astext == "Alerts"))
        assert alert.doc_type == "alert" and alert.number is None and alert.year is None
        f = s.scalar(select(File).where(File.source_url.like("%/UploadCDSCOWeb/%")))
        assert f is not None  # the real file URL behind the download page is kept
        assert fake is not None


def test_release_date_is_never_the_notification_date(sessions, store, india_cfg):
    with FakeServer() as srv:
        fake = FakeCdsco(srv)
        src = CdscoHubSource(india_cfg, cfg_for(india_cfg, "cdsco_hub", srv, FakeCdsco.HUB), HttpClient(FAST),
                             {"limit_per_section": 1})
        items = list(src.list_items())
        for it in items:
            fake.files[it.raw["num_id"] or ""] = make_pdf("A notice that prints no date at all." + BODY)
        Pipeline(sessions, india_cfg, store).run_source(
            CdscoHubSource(india_cfg, cfg_for(india_cfg, "cdsco_hub", srv, FakeCdsco.HUB), HttpClient(FAST),
                           {"limit_per_section": 1}))
    with sessions() as s:
        for si in s.scalars(select(SourceItem).where(SourceItem.raw["num_id"].astext.is_not(None))):
            d = s.get(Document, si.document_id)
            assert d.notification_date is None  # the listing's release date stays in raw_dates only
            assert si.raw_dates.get("release_date")


class OneFile(BaseSource):
    """A single listing row with given bytes (used to send a 'CDSCO copy' through the CDSCO source rules)."""

    __test__ = False

    def __init__(self, india_cfg, key, data, title, section="Gazette Notifications page", name="copy.pdf"):
        super().__init__(india_cfg, next(s for s in india_cfg["sources"] if s["key"] == key))
        self.data, self.title, self.section, self.name = data, title, section, name

    def list_items(self):
        yield ListedItem(source_key="num:1", url=None, raw_title=self.title, raw={"section": self.section},
                         raw_dates={"release_date": "2026-Aug-14"},
                         expected_type=["pdf", "doc", "docx", "xls", "xlsx", "zip"], original_name=self.name)

    def fetch(self, item):
        return self.data


def gazette(number: str, dated: str, body: str) -> bytes:
    return make_pdf(f"MINISTRY OF HEALTH AND FAMILY WELFARE\nNOTIFICATION\nNew Delhi, the {dated}\n{number}.- {body}"
                    + BODY)


def test_cdsco_copy_attaches_to_the_egazette_document(sessions, store, india_cfg):
    from tests.test_number_identity import MemorySource

    pipe = Pipeline(sessions, india_cfg, store)
    body = "Whereas a draft of certain rules further to amend the Medical Devices Rules, 2017 ... hereby makes rules."
    pipe.run_source(MemorySource(india_cfg, "egazette", [("a", gazette("G.S.R. 743(E)", "14th August, 2026", body),
                                                          "2026-08-19")]))
    copy = gazette("G.S.R. 743(E)", "14th August, 2026", body + " [CDSCO copy, other scan]")
    r = pipe.run_source(OneFile(india_cfg, "cdsco_gazette", copy, "2026.08.14 G.S.R. 743(E)_Amendment in MD Rules"))
    assert r.counts["documents_new"] == 0 and r.counts["files_new"] == 1
    with sessions() as s:
        d = s.scalar(select(Document).where(Document.number == "743(E)"))
        assert d.year == 2026 and s.query(DocumentFile).filter(DocumentFile.document_id == d.id).count() == 2


def test_circular_citing_a_rule_is_not_that_rule(sessions, store, india_cfg):
    pipe = Pipeline(sessions, india_cfg, store)
    circ = make_pdf("F. No. 29/Misc./3/2017-DC(292)\nCIRCULAR\nDated: 15.09.2025\nSubject: Subsequent importer "
                    "pathway for medical devices. As per G.S.R. 102(E) dated 11.02.2020 and the Medical Devices "
                    "Rules, 2017, applicants may apply as follows for medical devices." + BODY)
    pipe.run_source(OneFile(india_cfg, "cdsco_hub", circ, "Circular regarding subsequent importer", "Public Notices"))
    with sessions() as s:
        d = s.scalar(select(Document))
        assert d.number is None and d.doc_type == "circular"
        assert d.notification_date.isoformat() == "2025-09-15"
        assert d.relevance == "in_scope"


def test_draft_guidance_is_marked_draft(sessions, store, india_cfg):
    pipe = Pipeline(sessions, india_cfg, store)
    g = make_pdf("Draft Guidance Document on Medical Device Software for stakeholder comments. Medical devices "
                 "software ... medical devices." + BODY)
    pipe.run_source(OneFile(india_cfg, "cdsco_hub", g, "Draft guidance document on Medical Device Software",
                            "Public Notices"))
    with sessions() as s:
        d = s.scalar(select(Document))
        assert (d.doc_type, d.is_draft) == ("guidance", True)


def test_unclear_type_needs_review(sessions, store, india_cfg):
    pipe = Pipeline(sessions, india_cfg, store)
    pipe.run_source(OneFile(india_cfg, "cdsco_hub", make_pdf("Some text about devices." + BODY), "Workshop photos",
                            "News"))
    with sessions() as s:
        d = s.scalar(select(Document))
        assert d.doc_type == "other" and "document type unclear" in d.review_notes


def test_word_file_is_stored_without_text(sessions, store, india_cfg):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", "<w:document/>")
        z.writestr("[Content_Types].xml", "<Types/>")
    pipe = Pipeline(sessions, india_cfg, store)
    r = pipe.run_source(OneFile(india_cfg, "cdsco_hub", buf.getvalue(), "Form MD-7 specimen", "Processes",
                                name="FormMD7.docx"))
    assert r.status == "success"
    with sessions() as s:
        f = s.scalar(select(File))
        assert (f.mime_type.endswith("wordprocessingml.document"), f.text_status, f.path.endswith(".docx")) == \
            (True, "not_extracted", True)
        d = s.scalar(select(Document))
        assert d.doc_type == "form" and d.relevance == "needs_review"  # no readable text


@pytest.mark.parametrize("raw,clean", [("2026.11.20 S.O. 6380(E)_Notificationâ\u0080\u008b", "2026.11.20 S.O. "
                                                                                                   "6380(E)_Notification")])
def test_title_clean_keeps_raw(sessions, store, india_cfg, raw, clean):
    pipe = Pipeline(sessions, india_cfg, store)
    pipe.run_source(OneFile(india_cfg, "cdsco_gazette", make_pdf("x" + BODY), raw))
    with sessions() as s:
        si = s.scalar(select(SourceItem))
        assert si.raw_title == raw and si.title_clean == clean


def test_cited_date_is_not_the_document_date(sessions, store, india_cfg):
    pipe = Pipeline(sessions, india_cfg, store)
    g = make_pdf("Guidance Document for obtaining Free Sale Certificate for medical devices. Under the Medical "
                 "Devices Rules, 2017 notified vide G.S.R. 78(E) dated 31.01.2017, applicants for medical devices "
                 "may apply as follows." + BODY)
    pipe.run_source(OneFile(india_cfg, "cdsco_hub", g, "Guidance Document for obtaining Free sale certificate",
                            "Guideline"))
    with sessions() as s:
        assert s.scalar(select(Document)).notification_date is None


def test_broken_iframe_path_is_repaired_only_if_the_server_has_the_file(sessions, store, india_cfg):
    with FakeServer() as srv:
        fake = FakeCdsco(srv)
        good = make_pdf("Dated: 30.10.2018 Notice about medical devices import." + BODY)
        srv.routes["/opencms/resources/UploadCDSCOWeb/2018/x/gsr1074.pdf"] = lambda n: (200, {}, good)
        orig = fake.default

        def default(path, n):
            if "download_file_division.jsp" in path:
                return 200, {"Content-Type": "text/html"}, b"<iframe src='/UploadCDSCOWeb/2018/x/gsr1074.pdf'></iframe>"
            if path.startswith("/UploadCDSCOWeb/"):
                return 404, {}, b"not found"
            return orig(path, n)

        srv.default = default
        src = CdscoGazetteSource(india_cfg, cfg_for(india_cfg, "cdsco_gazette", srv, FakeCdsco.GAZ), HttpClient(FAST),
                                 {"limit_per_section": 1})
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "success"
    with sessions() as s:
        assert s.scalar(select(File)).source_url.endswith("/opencms/resources/UploadCDSCOWeb/2018/x/gsr1074.pdf")
