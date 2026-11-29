"""Live testing on a Wix/Cloudflare site showed auditor IPs get 429s mid-crawl.
Rate limits must produce an INCONCLUSIVE report, never fake site issues."""
import http.server
import json
import threading

import pytest

import bot_access
import seo_lib
import site_audit
from seo_lib import RobotsTxt


def server(limit_after: int):
    count = {"n": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            count["n"] += 1
            if count["n"] > limit_after:
                self.send_response(429)
                self.send_header("Retry-After", "0")
                self.send_header("Server", "cloudflare")
                self.send_header("CF-RAY", "x")
                self.end_headers()
                self.wfile.write(b"rate limited")
                return
            if self.path == "/robots.txt":
                body, ctype = b"User-agent: *\nAllow: /\n", "text/plain"
            elif self.path == "/sitemap.xml":
                body, ctype = b"<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'></urlset>", "application/xml"
            else:
                links = "".join(f'<a href="/p{i}">p{i}</a>' for i in range(30))
                body = (f"<html lang='en'><head><title>Page {self.path} of the test shop</title><meta name='viewport' content='x'>"
                        f"<link rel='canonical' href='http://{self.headers['Host']}{self.path}'></head><body><h1>Shop</h1>"
                        f"<p>{'word ' * 80}</p>{links}</body></html>").encode()
                ctype = "text/html"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}", count


@pytest.fixture(autouse=True)
def fast_retries(monkeypatch):
    monkeypatch.setattr(seo_lib, "MAX_RETRY_WAIT", 0.0)
    monkeypatch.setattr(site_audit.time, "sleep", lambda s: None)
    monkeypatch.setattr(seo_lib.time, "sleep", lambda s: None)


def test_crawl_stops_and_reports_inconclusive_without_fake_issues(tmp_path):
    srv, base, count = server(limit_after=6)
    out = tmp_path / "r"
    site_audit.main([base + "/", "--delay", "0", "--max-pages", "40", "--out", str(out)])
    rep = json.loads((tmp_path / "r.json").read_text())
    srv.shutdown()
    assert rep["inconclusive"] and "rate-limited" in rep["inconclusive"]
    codes = {i["code"] for i in rep["issues"]}
    assert not any(c.startswith("http_4") for c in codes)          # 429 is not a page defect
    assert "orphan_page" not in codes and "no_sitemap_urls" not in codes
    assert count["n"] < 40 * 3                                       # it backed off / stopped
    assert "INCONCLUSIVE" in (tmp_path / "r.md").read_text()


def test_fetch_retries_then_succeeds():
    srv, base, count = server(limit_after=1000)
    f = seo_lib.fetch(base + "/")
    srv.shutdown()
    assert f.status == 200


def test_bot_access_inconclusive_when_baseline_rate_limited():
    srv, base, _ = server(limit_after=1)  # robots.txt ok, then everything 429
    robots = RobotsTxt.fetch_for(base + "/")
    res = bot_access.check_url(base + "/", ["Googlebot", "OAI-SearchBot"], robots, pause=0)
    srv.shutdown()
    assert "inconclusive" in res
    assert all(r["problems"] == [] for r in res["bots"].values())


def test_robots_429_is_treated_like_server_error():
    assert not RobotsTxt("", 429).can_fetch("Googlebot", "https://x.com/")
    assert RobotsTxt("", 404).can_fetch("Googlebot", "https://x.com/")
