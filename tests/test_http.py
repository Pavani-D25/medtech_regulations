"""HTTP client: retries/backoff on 429, 503 and timeouts; captcha and robots.txt gates; pacing; TLS settings.
All against a fake local server."""

import time

import pytest

from medtech.core.http import HttpClient, HttpConfig, HttpError, SourceBlocked, _TrustStoreAdapter
from tests.fake_server import FakeServer, ok

FAST = dict(min_delay=0, max_delay=0, backoff_base=0.01, backoff_max=0.05, retries=3, connect_timeout=2,
            read_timeout=2)


def client(**over) -> HttpClient:
    return HttpClient(HttpConfig(**{**FAST, **over}))


def test_retries_on_429_then_succeeds():
    with FakeServer() as srv:
        srv.routes["/r"] = lambda n: (429, {"Retry-After": "0"}, b"slow down") if n <= 2 else ok(b"done")
        c = client()
        r = c.get(srv.url + "/r")
        assert r.status_code == 200 and r.text == "done"
        assert srv.hits["/r"] == 3


def test_retries_on_503_then_succeeds():
    with FakeServer() as srv:
        srv.routes["/r"] = lambda n: (503, {}, b"busy") if n == 1 else ok()
        assert client().get(srv.url + "/r").status_code == 200
        assert srv.hits["/r"] == 2


def test_gives_up_after_retries():
    with FakeServer() as srv:
        srv.routes["/r"] = lambda n: (503, {}, b"busy")
        with pytest.raises(HttpError) as e:
            client(retries=3).get(srv.url + "/r")
        assert e.value.status == 503
        assert srv.hits["/r"] == 4  # first try + 3 retries


def test_retries_on_timeout_then_succeeds():
    def slow_first(n):
        if n == 1:
            time.sleep(1.5)  # longer than the client's read timeout
        return ok(b"late but fine")

    with FakeServer() as srv:
        srv.routes["/slow"] = slow_first
        c = client(read_timeout=0.5)
        r = c.get(srv.url + "/slow")
        assert r.text == "late but fine"
        outcomes = [o for u, o in c.attempts if u.endswith("/slow")]
        assert outcomes[0] in ("ReadTimeout", "ConnectionError") and outcomes[-1] == "200"


def test_no_retry_on_404():
    with FakeServer() as srv:
        r = client().get(srv.url + "/missing")
        assert r.status_code == 404 and srv.hits["/missing"] == 1


def test_captcha_page_stops_source():
    with FakeServer() as srv:
        srv.routes["/list"] = lambda n: ok(b"<html><body><img src='Captcha.aspx'> enter the code</body></html>",
                                           "text/html")
        with pytest.raises(SourceBlocked):
            client().get(srv.url + "/list")


def test_login_page_stops_source():
    with FakeServer() as srv:
        srv.routes["/list"] = lambda n: ok(b"<html><form><input type='password' name='p'></form></html>", "text/html")
        with pytest.raises(SourceBlocked):
            client().get(srv.url + "/list")


def test_robots_disallow_is_respected():
    with FakeServer() as srv:
        srv.routes["/robots.txt"] = lambda n: ok(b"User-agent: *\nDisallow: /private\n")
        srv.routes["/private/doc.pdf"] = lambda n: ok(b"%PDF-1.4")
        c = client()
        with pytest.raises(SourceBlocked):
            c.get(srv.url + "/private/doc.pdf")
        assert srv.hits["/private/doc.pdf"] == 0  # never fetched
        assert c.get(srv.url + "/robots.txt").status_code == 200


def test_missing_robots_allows_everything():
    with FakeServer() as srv:
        srv.routes["/doc"] = lambda n: ok()
        assert client().get(srv.url + "/doc").status_code == 200
        assert srv.hits["/robots.txt"] == 1  # asked once, 404 = allowed


def test_pacing_between_requests_to_same_host():
    with FakeServer() as srv:
        srv.routes["/a"] = lambda n: ok()
        c = client(min_delay=0.3, max_delay=0.3)
        c.get(srv.url + "/a")
        c.get(srv.url + "/a")
        t = srv.times["/a"]
        assert t[1] - t[0] >= 0.28


def test_tls_verification_is_on_and_uses_os_trust_store():
    c = client()
    assert c.session.verify is True
    assert isinstance(c.session.get_adapter("https://example.org/"), _TrustStoreAdapter)
    assert "@" not in c.cfg.user_agent  # no e-mail or other personal detail in the User-Agent
