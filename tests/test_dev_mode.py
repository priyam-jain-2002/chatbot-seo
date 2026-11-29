"""Auditing a local dev/preview server whose code (correctly) points canonicals, links and sitemap at production."""
import http.server
import json
import threading
from pathlib import Path

import site_audit

PROD = "https://www.mysite.com"
PAGES = {"/": "<a href='/about'>About</a><a href='https://www.mysite.com/pricing'>Pricing</a>",
         "/about": "<a href='/'>Home</a>", "/pricing": "<a href='/'>Home</a>"}


def dev_server():
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            p = self.path
            if p == "/robots.txt":
                b, ct = f"User-agent: *\nAllow: /\nSitemap: {PROD}/sitemap.xml\n".encode(), "text/plain"
            elif p == "/sitemap.xml":
                b = ("<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>" + "".join(f"<url><loc>{PROD}{u}</loc></url>" for u in PAGES) + "</urlset>").encode()
                ct = "application/xml"
            elif p in PAGES:
                b = (f"<html lang='en'><head><title>Page {p} of my site</title><meta name='viewport' content='x'>"
                     f"<meta name='description' content='A description long enough for this test page on my site.'>"
                     f"<link rel='canonical' href='{PROD}{p}'></head><body><main><h1>H</h1><p>{'word ' * 80}</p>{PAGES[p]}</main></body></html>").encode()
                ct = "text/html"
            else:
                self.send_response(404); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(b)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_dev_mode_maps_production_origin_to_local(tmp_path):
    srv, base = dev_server()
    out = tmp_path / "dev"
    site_audit.main([base + "/", "--site-url", PROD, "--delay", "0", "--out", str(out)])
    srv.shutdown()
    rep = json.loads(Path(str(out) + ".json").read_text())
    codes = {i["code"] for i in rep["issues"]}
    audited = {p["url"].replace(base, "") for p in rep["pages"] if p.get("status") == 200}
    assert audited == {"/", "/about", "/pricing"}                 # absolute production links followed locally
    assert rep["sitemap_urls"] == 3                               # production sitemap URL read from local server
    assert not codes & {"cross_domain_canonical", "no_sitemap_urls", "sitemap_unreachable", "sitemap_url_not_canonical",
                        "sitemap_cross_host", "host_variant_not_redirected"}
    assert "orphan_page" not in codes
    assert rep["dev_mode"]["site_url"].rstrip("/") == PROD


def test_without_site_url_local_canonical_mismatch_is_still_reported(tmp_path):
    srv, base = dev_server()
    out = tmp_path / "live"
    site_audit.main([base + "/", "--delay", "0", "--out", str(out)])
    srv.shutdown()
    codes = {i["code"] for i in json.loads(Path(str(out) + ".json").read_text())["issues"]}
    assert "cross_domain_canonical" in codes                      # live-mode behaviour unchanged
