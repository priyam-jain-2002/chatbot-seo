"""FMEA #5/#4: soft 404s, canonical-host variants, and nav/footer text masking empty main content."""
import site_audit
from seo_lib import Fetched


def fx(url, status=200, final=None, body=b"<html><title>Page</title><body><h1>x</h1></body></html>", redirects=None):
    return Fetched(url, final or url, status, {"content-type": "text/html"}, body, redirects or [], 1)


def test_soft_404_detected(monkeypatch):
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 200))
    au = site_audit.Audit("https://e.com/", 5, 0, True)
    au.check_soft_404()
    assert any(i["code"] == "soft_404" for i in au.issues)


def test_real_404_not_flagged(monkeypatch):
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 404))
    au = site_audit.Audit("https://e.com/", 5, 0, True)
    au.check_soft_404()
    assert not any(i["code"] == "soft_404" for i in au.issues)


def test_host_variants_must_redirect_to_canonical(monkeypatch):
    canon = "https://www.e.com/"
    def fake(u, *a, **k):
        if u == "http://www.e.com/":
            return fx(u, 200)                                   # http served without redirect -> bad
        if u == "https://e.com/":
            return fx(u, 200, final=canon, redirects=[(301, canon)])  # apex redirects -> good
        if u == "http://e.com/":
            return Fetched(u, u, None, {}, b"", [], 1, error="ConnectionError")  # unreachable -> skip
        return fx(u, 200)
    monkeypatch.setattr(site_audit, "fetch", fake)
    au = site_audit.Audit(canon, 5, 0, True)
    au.check_host_variants()
    bad = [i for i in au.issues if i["code"] == "host_variant_not_redirected"]
    assert [i["url"] for i in bad] == ["http://www.e.com/"]


def test_thin_main_content_masked_by_nav(monkeypatch):
    nav = "<nav>" + " ".join(f"<a href='/c{i}'>Category {i} link</a>" for i in range(40)) + "</nav>"
    html = f"<html lang='en'><head><title>App page here</title></head><body>{nav}<main><div id='root'></div></main><footer>{'footer words ' * 20}</footer></body></html>"
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 200, body=html.encode()))
    au = site_audit.Audit("https://e.com/", 5, 0, True)
    au.audit_page("https://e.com/app")
    assert any(i["code"] == "thin_raw_html" for i in au.issues)


def test_rate_limited_variant_is_not_a_finding(monkeypatch):
    canon = "https://www.e.com/"
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 200) if u == canon else fx(u, 429))
    au = site_audit.Audit(canon, 5, 0, True)
    au.check_host_variants()
    assert not any(i["code"] == "host_variant_not_redirected" for i in au.issues)


def test_short_server_rendered_page_is_thin_content_not_js_problem(monkeypatch):
    # Found by the e2e run: a 46-word server-rendered About page was misdiagnosed as client-rendered.
    html = "<html lang='en'><head><title>About us page</title></head><body><main><h1>About</h1><p>" + "word " * 40 + "</p></main></body></html>"
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 200, body=html.encode()))
    au = site_audit.Audit("https://e.com/", 5, 0, True)
    au.audit_page("https://e.com/about")
    codes = {i["code"] for i in au.issues}
    assert "thin_content" in codes and "thin_raw_html" not in codes


def test_empty_app_shell_is_js_problem(monkeypatch):
    html = "<html lang='en'><head><title>App</title></head><body><div id='__next'></div><script src='/app.js'></script></body></html>"
    monkeypatch.setattr(site_audit, "fetch", lambda u, *a, **k: fx(u, 200, body=html.encode()))
    au = site_audit.Audit("https://e.com/", 5, 0, True)
    au.audit_page("https://e.com/app")
    assert any(i["code"] == "thin_raw_html" and i["severity"] == "high" for i in au.issues)
