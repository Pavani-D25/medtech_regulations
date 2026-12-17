"""A scriptable local HTTP server for tests (no network, nothing leaves the machine)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from urllib.parse import parse_qsl
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# a route returns (status, headers, body) for the n-th hit (1-based)
Route = Callable[[int], tuple[int, dict, bytes]]
# a POST route gets (n-th hit, form fields, request headers)
PostRoute = Callable[[int, dict, dict], tuple[int, dict, bytes]]


class FakeServer:
    def __init__(self):
        self.routes: dict[str, Route] = {}
        self.post_routes: dict[str, PostRoute] = {}
        self.default = None  # optional callable(path, n) for paths without a route
        self.posts: list[tuple[str, dict]] = []
        self.hits: dict[str, int] = defaultdict(int)
        self.times: dict[str, list[float]] = defaultdict(list)
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                path = self.path.split("?")[0]
                server.hits[path] += 1
                server.times[path].append(time.monotonic())
                route = server.routes.get(path)
                if route:
                    status, headers, body = route(server.hits[path])
                elif server.default:
                    status, headers, body = server.default(self.path, server.hits[path])
                else:
                    status, headers, body = 404, {}, b"not found"
                try:
                    self.send_response(status)
                    for k, v in headers.items():
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass  # client gave up (timeout test)

            def do_POST(self):  # noqa: N802
                path = self.path.split("?")[0]
                server.hits["POST " + path] += 1
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")
                form = dict(parse_qsl(body, keep_blank_values=True))
                server.posts.append((path, form))
                route = server.post_routes.get(path)
                status, headers, out = (route(server.hits["POST " + path], form, dict(self.headers)) if route
                                        else (404, {}, b"not found"))
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *a):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


def ok(body: bytes = b"ok", ctype: str = "text/plain") -> tuple[int, dict, bytes]:
    return 200, {"Content-Type": ctype}, body
