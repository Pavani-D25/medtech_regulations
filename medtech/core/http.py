"""Polite HTTP client shared by every scraper.

- TLS: certificates are verified against the operating-system trust store (truststore), which fills in
  intermediate certificates some government servers fail to send. Verification is never switched off.
- 1-2 s (configurable) random pause between requests to the same host.
- Timeouts; retries with exponential backoff on 429, 5xx and connection errors / timeouts (Retry-After honoured,
  capped).
- robots.txt is read once per host; disallowed URLs are refused, not fetched.
- A neutral User-Agent (no personal details).
- If an HTML answer looks like a captcha or login page, SourceBlocked is raised so the caller stops that source.
"""

from __future__ import annotations

import random
import re
import ssl
import threading
import time
import urllib.robotparser
from dataclasses import dataclass, field
from urllib.parse import urlparse

import requests
import truststore
from requests.adapters import HTTPAdapter

from medtech.config import USER_AGENT

RETRY_STATUS = {429, 500, 502, 503, 504}
DEFAULT_GATE_PATTERNS = [
    r"(?i)captcha",
    r"(?i)<input[^>]+type=[\"']?password",
    r"(?i)g-recaptcha|hcaptcha",
]


class SourceBlocked(RuntimeError):
    """A captcha, login form or robots.txt rule stands in the way; the source must stop (never bypassed)."""


class HttpError(RuntimeError):
    def __init__(self, msg: str, status: int | None = None):
        super().__init__(msg)
        self.status = status


@dataclass
class HttpConfig:
    min_delay: float = 1.0
    max_delay: float = 2.0
    connect_timeout: float = 20.0
    read_timeout: float = 120.0
    retries: int = 3  # extra attempts after the first
    backoff_base: float = 2.0  # seconds; doubles every retry
    backoff_max: float = 60.0
    respect_robots: bool = True
    user_agent: str = USER_AGENT
    gate_patterns: list[str] = field(default_factory=lambda: list(DEFAULT_GATE_PATTERNS))

    @classmethod
    def from_dict(cls, d: dict | None) -> "HttpConfig":
        d = dict(d or {})
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known)


class _TrustStoreAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # verify_mode stays CERT_REQUIRED
        return super().init_poolmanager(*args, **kwargs)


class HttpClient:
    def __init__(self, config: HttpConfig | None = None):
        self.cfg = config or HttpConfig()
        self.session = requests.Session()
        self.session.headers["User-Agent"] = self.cfg.user_agent
        self.session.verify = True
        self.session.mount("https://", _TrustStoreAdapter())
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._gates = [re.compile(p) for p in self.cfg.gate_patterns]
        self.attempts: list[tuple[str, str]] = []  # (url, outcome) for diagnostics and tests

    # -- politeness -------------------------------------------------------------------------------------------
    def _pace(self, host: str) -> None:
        with self._lock:
            gap = random.uniform(self.cfg.min_delay, self.cfg.max_delay)
            wait = self._last.get(host, 0.0) + gap - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()

    def _robots_ok(self, url: str) -> bool:
        if not self.cfg.respect_robots:
            return True
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self._send("GET", f"{base}/robots.txt", check_robots=False)
                if r.status_code == 200 and "html" not in (r.headers.get("Content-Type") or "").lower():
                    rp.parse(r.text.splitlines())
                elif r.status_code in (401, 403):
                    rp.disallow_all = True
                else:
                    rp.allow_all = True  # 404 etc.: no robots.txt = nothing disallowed
            except HttpError:
                rp.allow_all = True
            self._robots[base] = rp
        return self._robots[base].can_fetch(self.cfg.user_agent, url)

    def _backoff(self, attempt: int, resp: requests.Response | None) -> float:
        delay = self.cfg.backoff_base * (2 ** (attempt - 1))
        if resp is not None and resp.headers.get("Retry-After", "").isdigit():
            delay = max(delay, float(resp.headers["Retry-After"]))
        return min(delay, self.cfg.backoff_max)

    # -- requests ---------------------------------------------------------------------------------------------
    def _send(self, method: str, url: str, check_robots: bool = True, **kw) -> requests.Response:
        if check_robots and not self._robots_ok(url):
            raise SourceBlocked(f"robots.txt disallows {url}")
        kw.setdefault("timeout", (self.cfg.connect_timeout, self.cfg.read_timeout))
        host = urlparse(url).netloc
        last_err: str = ""
        resp: requests.Response | None = None
        for attempt in range(1, self.cfg.retries + 2):
            self._pace(host)
            resp = None
            try:
                resp = self.session.request(method, url, **kw)
            except requests.exceptions.SSLError as e:
                self.attempts.append((url, "tls-error"))
                raise HttpError(f"TLS verification failed for {url}: {e}") from e  # never retried or bypassed
            except (requests.ConnectionError, requests.Timeout) as e:
                last_err = f"{type(e).__name__}: {e}"
                self.attempts.append((url, type(e).__name__))
            else:
                self.attempts.append((url, str(resp.status_code)))
                if resp.status_code not in RETRY_STATUS:
                    return resp
                last_err = f"HTTP {resp.status_code}"
            if attempt <= self.cfg.retries:
                time.sleep(self._backoff(attempt, resp))
        raise HttpError(f"{method} {url} failed after {self.cfg.retries + 1} attempts: {last_err}",
                        resp.status_code if resp is not None else None)

    def check_gate(self, resp: requests.Response) -> None:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "html" not in ctype and not resp.content[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
            return
        body = resp.text[:200_000]
        for g in self._gates:
            if g.search(body):
                raise SourceBlocked(f"captcha/login page at {resp.url} (matched {g.pattern!r})")

    def check_gate_bytes(self, data: bytes, url: str | None = None) -> None:
        body = data[:200_000].decode("utf-8", errors="replace")
        for g in self._gates:
            if g.search(body):
                raise SourceBlocked(f"captcha/login page at {url} (matched {g.pattern!r})")

    def get(self, url: str, gate: bool = True, **kw) -> requests.Response:
        r = self._send("GET", url, **kw)
        if gate:
            self.check_gate(r)
        return r

    def post(self, url: str, gate: bool = True, **kw) -> requests.Response:
        r = self._send("POST", url, **kw)
        if gate:
            self.check_gate(r)
        return r
