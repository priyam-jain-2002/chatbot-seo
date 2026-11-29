"""FMEA #12 (per-bot robots directives), #9 (microdata/RDFa), #8 (crawl traps)."""
import http.server
import threading

import schema_validate
import site_audit
from seo_lib import parse_page


def test_googlebot_meta_applies_only_to_google():
    p = parse_page("https://e.com/", '<meta name="googlebot" content="noindex"><title>x</title>')
    assert not p.noindex and p.noindex_for("Googlebot") and not p.noindex_for("bingbot")


def test_scoped_x_robots_tag():
    p = parse_page("https://e.com/", "<title>x</title>", {"x-robots-tag": "bingbot: noindex, unavailable_after: 25 Jun 2030 15:00:00 PST"})
    assert not p.noindex and p.noindex_for("bingbot") and not p.noindex_for("Googlebot")
    q = parse_page("https://e.com/", "<title>x</title>", {"x-robots-tag": "noindex, nofollow"})
    assert q.noindex and q.noindex_for("Googlebot")


def test_microdata_and_rdfa_recognised():
    r = schema_validate.validate("https://e.com/", '<div itemscope itemtype="https://schema.org/Product"><span itemprop="name">X</span></div>'
                                 '<div vocab="https://schema.org/" typeof="Organization"><span property="name">Y</span></div>')
    msgs = " ".join(f["message"] for f in r["findings"])
    assert "No JSON-LD found" not in msgs and "Product" in msgs and "Organization" in msgs


def test_crawl_trap_does_not_eat_budget(tmp_path):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/":
                links = "".join(f'<a href="/calendar?d={i}">d{i}</a>' for i in range(60)) + '<a href="/about">About</a>'
            else:
                links = '<a href="/calendar?d=999">next</a>'
            body = f"<html><head><title>T {self.path}</title></head><body><main>{'w ' * 60}</main>{links}</body></html>".encode()
            self.send_response(200 if self.path not in ("/robots.txt", "/sitemap.xml") and "should-not-exist" not in self.path else 404)
            self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    au = site_audit.Audit(base + "/", 30, 0, False)
    au.check_robots(); au.crawl()
    srv.shutdown()
    assert base + "/about" in au.pages                         # real page reached within budget
    assert sum("calendar" in u for u in au.pages) <= site_audit.MAX_QUERY_VARIANTS
    assert any(i["code"] == "crawl_trap_suspected" for i in au.issues)
