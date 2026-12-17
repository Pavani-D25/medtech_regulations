"""e-Gazette scraper against a fake server that replays pages saved from the live site (tests/fixtures/egazette/).
Never touches egazette.gov.in. PDFs are generated, so no downloaded file is needed."""

from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select, text

from medtech.core.http import HttpClient, HttpConfig
from medtech.core.pipeline import Pipeline
from medtech.db.models import Document, DocumentFile, ScrapeRun, SourceItem, SourceWindow
from medtech.sources.india.egazette import EGazetteSource, months
from medtech.sources.india.egazette_session import classify
from tests.fake_server import FakeServer
from tests.helpers import make_pdf

FIX = Path(__file__).parent / "fixtures" / "egazette"
FAST = HttpConfig(min_delay=0, max_delay=0, retries=1, backoff_base=0.01, backoff_max=0.02, read_timeout=5)


def page(name: str) -> bytes:
    return (FIX / name).read_bytes()


def html(body: bytes):
    return 200, {"Content-Type": "text/html; charset=utf-8"}, body


def notice_pdf(file_id: str, number: str = "", device: bool = True, draft: bool = False) -> bytes:
    num = number or f"G.S.R. {int(file_id) % 100000}(E)"
    kind = ("The following draft of certain rules further to amend the Medical Devices Rules, 2017, is hereby "
            "published." if draft else "In exercise of the powers conferred, the Central Government hereby makes "
            "the following rules.")
    subject = ("These rules amend the Medical Devices Rules, 2017." if device
               else "These rules amend the Drugs Rules, 1945 for fixed dose combinations of tablets.")
    return make_pdf(f"MINISTRY OF HEALTH AND FAMILY WELFARE (Department of Health and Family Welfare)\n"
                    f"NOTIFICATION\nNew Delhi, the 14th August, 2026\n{num}.- {kind} {subject} "
                    f"[file {file_id}] " + "Text of the rules follows. " * 12)


class FakeEGazette:
    """Replays the ASP.NET flow: home -> sgzt -> SearchMenu -> SearchCategory?id=1 -> searches and pages."""

    def __init__(self, srv: FakeServer):
        self.srv = srv
        self.windows: dict[tuple[str, str, str], list[str] | str] = {}  # (part, from, to) -> fixture page(s)
        self.pdfs: dict[str, bytes] = {}  # "/WriteReadData/2026/275637.pdf" -> bytes
        self.viewer: bytes = page("viewpdf_2017_01_row0.html")
        self.current: list[str] = []
        srv.routes["/"] = lambda n: html(page("home.html"))
        srv.routes["/SearchMenu.aspx"] = lambda n: html(page("searchmenu.html"))
        srv.routes["/SearchCategory.aspx"] = lambda n: html(page("category_form.html"))
        srv.routes["/error.aspx"] = lambda n: html(page("error_page.html"))
        srv.routes["/ViewPDF.aspx"] = lambda n: html(self.viewer)
        srv.post_routes["/"] = self.post_home
        srv.post_routes["/SearchMenu.aspx"] = self.post_menu
        srv.post_routes["/SearchCategory.aspx"] = self.post_category
        self.search_posts = 0

    def redirect(self, to: str):
        return 302, {"Location": to}, b""

    def post_home(self, n, form, headers):
        if "Referer" not in headers or form.get("__EVENTTARGET") != "sgzt":
            return self.redirect("/error.aspx")
        return self.redirect("/SearchMenu.aspx")

    def post_menu(self, n, form, headers):
        if "Referer" not in headers or "btnCategory" not in form:
            return self.redirect("/error.aspx?aspxerrorpath=/SearchMenu.aspx")
        return self.redirect("/SearchCategory.aspx?id=1")

    def post_category(self, n, form, headers):
        if "Referer" not in headers:
            return self.redirect("/error.aspx")
        target = form.get("__EVENTTARGET", "")
        if target in ("ddlGazetteCategory", "ddlMinistry"):
            return html(page("category_form.html"))
        if target == "gvGazetteList":
            n_page = int(form["__EVENTARGUMENT"].split("$")[1])
            return html(page(self.current[n_page - 1]))
        if any(k.endswith("imgbtndownload.x") for k in form):
            return html(page("button_2017_01_row0.html"))
        if "ImgSubmitDetails.x" in form:
            self.search_posts += 1
            key = (form["ddlPartSection"], form["txtDateFrom"], form["txtDateTo"])
            got = self.windows.get(key)
            if got is None:
                return html(page("empty.html"))
            if got == "ERROR":
                return self.redirect("/error.aspx?aspxerrorpath=/SearchCategory.aspx")
            self.current = [got] if isinstance(got, str) else got
            return html(page(self.current[0]))
        return html(page("category_form.html"))

    def serve_pdfs(self):
        for path, data in self.pdfs.items():
            self.srv.routes[path] = (lambda d: (lambda n: (200, {"Content-Type": "application/pdf"}, d)))(data)


def ids_in(fixture: str) -> list[str]:
    p = classify("https://x/SearchCategory.aspx?id=1", page(fixture).decode("utf-8"), "SearchCategory")
    return [re.search(r"(\d{5,7})\s*\)?$", r["UGID"]).group(1) for r in p.rows]


@pytest.fixture
def eg_cfg(india_cfg):
    return next(s for s in india_cfg["sources"] if s["key"] == "egazette")


def make_source(india_cfg, eg_cfg, srv, **params) -> EGazetteSource:
    cfg = {**eg_cfg, "base_url": srv.url + "/"}
    return EGazetteSource(india_cfg, cfg, HttpClient(FAST), params)


def aug_2026(fake: FakeEGazette):
    fake.windows[("8", "01-Aug-2026", "31-Aug-2026")] = "results_2026_08_3i.html"
    fake.windows[("9", "01-Aug-2026", "31-Aug-2026")] = "results_2026_08_3ii.html"
    for fid in ids_in("results_2026_08_3i.html"):
        fake.pdfs[f"/WriteReadData/2026/{fid}.pdf"] = notice_pdf(fid, device=fid in ("275637", "275639"))
    for fid in ids_in("results_2026_08_3ii.html"):
        fake.pdfs[f"/WriteReadData/2026/{fid}.pdf"] = notice_pdf(fid, number=f"S.O. {fid[-4:]}(E)", device=False)
    fake.serve_pdfs()


# ------------------------------------------------------------------------------------------------ tests


def test_month_windows():
    assert list(months(date(2026, 7, 15), date(2026, 9, 3))) == [
        (date(2026, 7, 15), date(2026, 7, 31)), (date(2026, 8, 1), date(2026, 8, 31)),
        (date(2026, 9, 1), date(2026, 9, 3))]


def test_page_classification():
    url = "https://egazette.gov.in/SearchCategory.aspx?id=5"
    assert classify(url, page("results_2026_08_3i.html").decode(), "SearchCategory").kind == "results"
    assert classify(url, page("empty.html").decode(), "SearchCategory").kind == "empty"
    # a validation answer and an error page are NOT "no results"
    assert classify(url, page("validation_error.html").decode(), "SearchCategory").kind == "unknown"
    assert classify("https://egazette.gov.in/error.aspx", page("error_page.html").decode(), "SearchCategory").kind == "error"
    assert classify("https://egazette.gov.in/Default.aspx", page("home.html").decode(), "SearchCategory").kind == "expired"


def test_gazette_id_formats(india_cfg, eg_cfg):
    src = EGazetteSource(india_cfg, eg_cfg, None, {})
    assert src.gazette_id("CG-DL-E-21082026-275637") == ("275637", 2026)
    assert src.gazette_id("NOT available ( 173925 )") == ("173925", None)
    assert src.gazette_id("something else") == (None, None)


def test_august_2026_both_parts(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        aug_2026(fake)
        src = make_source(india_cfg, eg_cfg, srv, date_from="2026-08-01", date_to="2026-08-31")
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "success", r
    assert (r.counts["items_found"], r.counts["files_new"], r.counts["documents_new"]) == (9, 9, 9)
    with sessions() as s:
        wins = {w.window_key: (w.status, w.rows_expected, w.rows_listed) for w in s.scalars(select(SourceWindow))}
        assert wins == {"mohfw_3i:2026-08": ("complete", 5, 5), "mohfw_3ii:2026-08": ("complete", 4, 4)}
        rel = dict(s.execute(select(Document.relevance, text("count(*)")).group_by(Document.relevance)).all())
        assert rel == {"in_scope": 2, "out_of_scope": 7}
        d = s.scalar(select(Document).where(Document.relevance == "in_scope"))
        assert "medical devices rules" in d.relevance_evidence.lower() and d.relevance_keywords == ["medical devices"]
        item = s.scalar(select(SourceItem).where(SourceItem.source_key == "egz:275637"))
        assert item.raw["gazette_id"] == "CG-DL-E-21082026-275637"
        assert item.raw_dates == {"issue_date": "19-Aug-2026", "publish_date": "21-Aug-2026"}
        doc = s.get(Document, item.document_id)
        assert (str(doc.issue_date), str(doc.publish_date), str(doc.notification_date)) == \
            ("2026-08-19", "2026-08-21", "2026-08-14")


def test_paging_reads_every_page(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        fake.windows[("8", "01-Jan-2025", "31-Jan-2025")] = ["results_2025_3i_p1.html", "results_2025_3i_p2.html"]
        for fid in ids_in("results_2025_3i_p1.html") + ids_in("results_2025_3i_p2.html"):
            fake.pdfs[f"/WriteReadData/2025/{fid}.pdf"] = notice_pdf(fid, device=False)
        fake.serve_pdfs()
        src = make_source(india_cfg, eg_cfg, srv, date_from="2025-01-01", date_to="2025-01-31", search="mohfw_3i")
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "success" and r.counts["items_found"] == 24 and r.counts["documents_new"] == 24
    with sessions() as s:
        w = s.scalar(select(SourceWindow))
        assert (w.status, w.rows_expected, w.rows_listed) == ("complete", 24, 24)


def test_empty_window_is_empty_and_error_is_never_zero(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        # 3(i): the site says "No Gazette Found"; 3(ii): the site answers with error.aspx every time
        fake.windows[("9", "21-Aug-2026", "21-Aug-2026")] = "ERROR"
        src = make_source(india_cfg, eg_cfg, srv, date_from="2026-08-21", date_to="2026-08-21")
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "partial" and "mohfw_3ii" in r.error
    with sessions() as s:
        wins = {w.window_key: (w.status, w.rows_expected) for w in s.scalars(select(SourceWindow))}
    assert wins["mohfw_3i:2026-08-21:2026-08-21"] == ("empty", 0)
    assert wins["mohfw_3ii:2026-08-21:2026-08-21"][0] == "failed"  # not 'empty', not 0
    assert fake.search_posts >= 1 + 3  # the failing window was retried with fresh sessions


def test_old_rows_use_button_when_id_url_fails(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        fake.windows[("8", "01-Jan-2017", "31-Jan-2017")] = "results_2017_01_3i.html"
        # the ID-based URL is missing for the first row; the viewer page points to another path
        fake.viewer = page("viewpdf_2017_01_row0.html").replace(b"173925.pdf", b"173925_real.pdf")
        for fid in ids_in("results_2017_01_3i.html"):
            if fid != "173925":
                fake.pdfs[f"/WriteReadData/2017/{fid}.pdf"] = notice_pdf(fid, device=False)
        fake.pdfs["/WriteReadData/2017/173925_real.pdf"] = notice_pdf("173925", number="G.S.R. 78(E)")
        fake.serve_pdfs()
        src = make_source(india_cfg, eg_cfg, srv, date_from="2017-01-01", date_to="2017-01-31", search="mohfw_3i")
        r = Pipeline(sessions, india_cfg, store).run_source(src)
    assert r.status == "success" and r.counts["items_found"] == 9 and r.counts["items_failed"] == 0
    with sessions() as s:
        si = s.scalar(select(SourceItem).where(SourceItem.source_key == "egz:173925"))
        assert si.raw["gazette_id"] == "NOT available ( 173925 )" and si.download_status == "ok"
        assert s.get(Document, si.document_id).number_display == "G.S.R. 78(E)"


def test_backfill_resumes_and_skips_settled_windows(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        aug_2026(fake)
        fake.windows[("8", "01-Jul-2026", "31-Jul-2026")] = "ERROR"  # July fails the first time
        pipe = Pipeline(sessions, india_cfg, store)
        r1 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-07-01", date_to="2026-08-31"))
        assert r1.status == "partial"
        del fake.windows[("8", "01-Jul-2026", "31-Jul-2026")]  # site fixed: July is really empty
        posts_before = fake.search_posts
        r2 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-07-01", date_to="2026-08-31"))
        assert r2.status == "success" and r2.counts["items_found"] == 0  # August settled: skipped
        assert fake.search_posts - posts_before == 1  # only the failed July 3(i) window was searched again
        r3 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-07-01", date_to="2026-08-31",
                                         force=True))
        assert r3.counts["items_unchanged"] == 9 and r3.counts["files_new"] == 0
    with sessions() as s:
        assert s.scalar(select(SourceWindow).where(SourceWindow.window_key == "mohfw_3i:2026-07")).status == "empty"


def test_failed_item_in_settled_window_is_retried(sessions, store, india_cfg, eg_cfg):
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        aug_2026(fake)
        good = fake.pdfs["/WriteReadData/2026/275299.pdf"]
        srv.routes["/WriteReadData/2026/275299.pdf"] = lambda n: (503, {}, b"down")
        pipe = Pipeline(sessions, india_cfg, store)
        r1 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-08-01", date_to="2026-08-31"))
        assert r1.status == "partial" and r1.counts["items_failed"] == 1
        srv.routes["/WriteReadData/2026/275299.pdf"] = lambda n: (200, {"Content-Type": "application/pdf"}, good)
        r2 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-08-01", date_to="2026-08-31"))
    assert r2.status == "success" and r2.counts["items_found"] == 0 and r2.counts["items_retried"] == 1
    assert r2.counts["documents_new"] == 1


def test_daily_mode_rechecks_recent_days(sessions, store, india_cfg, eg_cfg):
    today = date.today()
    start = today - timedelta(days=45)
    fmt = "%d-%b-%Y"
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        fake.windows[("8", start.strftime(fmt), today.strftime(fmt))] = "results_2026_08_3i.html"
        for fid in ids_in("results_2026_08_3i.html"):
            fake.pdfs[f"/WriteReadData/2026/{fid}.pdf"] = notice_pdf(fid)
        fake.serve_pdfs()
        pipe = Pipeline(sessions, india_cfg, store)
        r1 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, mode="daily"))
        r2 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, mode="daily"))
    assert r1.counts["documents_new"] == 5 and r1.counts["files_new"] == 5
    assert (r2.counts["items_found"], r2.counts["documents_new"], r2.counts["files_new"]) == (5, 0, 0)


def test_same_source_cannot_run_twice(sessions, store, india_cfg, eg_cfg, test_engine):
    pipe = Pipeline(sessions, india_cfg, store)
    with FakeServer() as srv:
        FakeEGazette(srv)
        src = make_source(india_cfg, eg_cfg, srv, date_from="2026-08-21", date_to="2026-08-21")
        assert pipe.run_source(src).status == "success"  # registers the source
        with sessions() as s:
            source_id = s.execute(text("SELECT id FROM source WHERE key = 'egazette'")).scalar()
        with test_engine.connect() as other:
            other.execute(text("SELECT pg_advisory_lock(7311, :s)"), {"s": source_id})
            r = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-08-21", date_to="2026-08-21"))
            other.execute(text("SELECT pg_advisory_unlock(7311, :s)"), {"s": source_id})
        assert r.status == "locked"
        r2 = pipe.run_source(make_source(india_cfg, eg_cfg, srv, date_from="2026-08-21", date_to="2026-08-21"))
        assert r2.status == "success", (r2.error, r2.counts)
    with sessions() as s:
        assert s.query(ScrapeRun).count() == 2  # the locked attempt created no run


def test_file_with_two_notifications_gives_two_documents(sessions, store, india_cfg, eg_cfg):
    two = make_pdf("MINISTRY OF HEALTH AND FAMILY WELFARE\nNOTIFICATION\nNew Delhi, the 3rd March, 2026\n"
                   "G.S.R. 101(E).- In exercise of the powers conferred, the Central Government hereby makes the "
                   "following rules to amend the Medical Devices Rules, 2017. " + "Text. " * 20 +
                   "\nNOTIFICATION\nNew Delhi, the 4th March, 2026\nG.S.R. 102(E).- In exercise of the powers "
                   "conferred, the Central Government hereby makes the following rules for drugs. " + "Text. " * 20)
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        fake.windows[("8", "01-Aug-2026", "31-Aug-2026")] = "results_2026_08_3i.html"
        for fid in ids_in("results_2026_08_3i.html"):
            fake.pdfs[f"/WriteReadData/2026/{fid}.pdf"] = two if fid == "275641" else notice_pdf(fid)
        fake.serve_pdfs()
        src = make_source(india_cfg, eg_cfg, srv, date_from="2026-08-01", date_to="2026-08-31", search="mohfw_3i")
        Pipeline(sessions, india_cfg, store).run_source(src)
    with sessions() as s:
        si = s.scalar(select(SourceItem).where(SourceItem.source_key == "egz:275641"))
        docs = s.scalars(select(Document).join(DocumentFile).where(DocumentFile.file_id == si.last_file_id)
                         .order_by(Document.number)).all()
        assert [(d.number_display, str(d.notification_date), d.relevance) for d in docs] == [
            ("G.S.R. 101(E)", "2026-03-03", "in_scope"), ("G.S.R. 102(E)", "2026-03-04", "out_of_scope")]
        # 2 headings, 2 notifications, each with number and date: nothing to review
        assert all(d.review_status == "auto" and d.review_notes is None for d in docs)


def test_more_headings_than_notifications_needs_review(sessions, store, india_cfg, eg_cfg):
    odd = make_pdf("NOTIFICATION\nNew Delhi, the 3rd March, 2026\nG.S.R. 101(E).- In exercise of the powers "
                   "the Central Government hereby makes the following rules. " + "Text. " * 20 +
                   "\nNOTIFICATION\nNew Delhi, the 4th March, 2026\nIn exercise of powers (number illegible) "
                   + "Text. " * 20)
    with FakeServer() as srv:
        fake = FakeEGazette(srv)
        fake.windows[("8", "01-Aug-2026", "31-Aug-2026")] = "results_2026_08_3i.html"
        for fid in ids_in("results_2026_08_3i.html"):
            fake.pdfs[f"/WriteReadData/2026/{fid}.pdf"] = odd if fid == "275641" else notice_pdf(fid)
        fake.serve_pdfs()
        src = make_source(india_cfg, eg_cfg, srv, date_from="2026-08-01", date_to="2026-08-31", search="mohfw_3i")
        Pipeline(sessions, india_cfg, store).run_source(src)
    with sessions() as s:
        d = s.scalar(select(Document).where(Document.number == "101(E)"))
        assert d.review_status == "needs_review" and "2 notification headings but 1" in d.review_notes
