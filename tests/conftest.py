"""Local fixture website served over HTTP so every tool is tested offline."""
import http.server
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "scripts"))
SITE = ROOT / "fixtures" / "site"

ROUTES = {"/": "index.html", "/hi/": "hi.html", "/products/gloves": "gloves.html", "/noindex-page": "noindex.html",
          "/js-only": "jsonly.html", "/orphan": "orphan.html", "/robots.txt": "robots.txt", "/sitemap.xml": "sitemap.xml"}


def make_handler(base: str):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            ua = self.headers.get("User-Agent", "")
            path = self.path.split("?")[0]
            if path == "/redirect-old":
                self.send_response(301)
                self.send_header("Location", "/products/gloves")
                self.end_headers()
                return
            # Simulated WAF: challenge ClaudeBot / Claude-SearchBot on product pages (like a CDN bot rule)
            if path.startswith("/products/") and "Claude-SearchBot" in ua:
                body = b"<html><title>Just a moment...</title><body>challenge-platform</body></html>"
                self.send_response(403)
                self.send_header("Server", "cloudflare")
                self.send_header("CF-RAY", "abc")
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/key123456789.txt":
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"key123456789")
                return
            fn = ROUTES.get(path)
            if not fn:
                self.send_response(404)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><title>Not found</title></html>")
                return
            body = (SITE / fn).read_text(encoding="utf-8").replace("{BASE}", base).encode("utf-8")
            ctype = "text/plain" if fn.endswith(".txt") else "application/xml" if fn.endswith(".xml") else "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            if path == "/orphan":
                self.send_header("X-Robots-Tag", "nosnippet")
            self.end_headers()
            self.wfile.write(body)
    return H


@pytest.fixture(scope="session")
def site():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), None)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    srv.RequestHandlerClass = make_handler(base)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield base
    srv.shutdown()
