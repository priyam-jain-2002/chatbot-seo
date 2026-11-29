"""End-to-end tests of each tool against the local fixture site."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import bot_access
import generate
import schema_generator
import schema_validate
import site_audit
from seo_lib import RobotsTxt, parse_page, parse_sitemap

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def codes(rep, url_suffix=None):
    return {i["code"] for i in rep["issues"] if url_suffix is None or (i["url"] or "").endswith(url_suffix)}


@pytest.fixture(scope="module")
def audit(site, tmp_path_factory):
    out = tmp_path_factory.mktemp("a") / "rep"
    rc = site_audit.main([site + "/", "--delay", "0", "--max-pages", "50", "--out", str(out), "--fail-on", "critical"])
    rep = json.loads(Path(str(out) + ".json").read_text())
    rep["_rc"] = rc
    rep["_md"] = Path(str(out) + ".md").read_text()
    return rep


def test_audit_finds_page_level_problems(audit):
    assert "noindex" in codes(audit, "/noindex-page")
    assert "sitemap_url_noindex" in codes(audit, "/noindex-page")
    assert "sitemap_url_redirects" in codes(audit, "/redirect-old")
    assert "http_404" in codes(audit, "/broken")
    assert "thin_raw_html" in codes(audit, "/js-only")          # client-rendered content
    assert "jsonld_invalid" in codes(audit, "/products/gloves")
    assert "deprecated_rich_type" in codes(audit, "/products/gloves")  # FAQPage
    assert "nosnippet" in codes(audit, "/orphan")               # X-Robots-Tag header
    assert "bad_hreflang_code" in codes(audit, "/hi/")          # EN_UK
    assert "img_no_alt" in codes(audit, "/")


def test_audit_finds_site_level_problems(audit):
    c = codes(audit)
    assert "orphan_page" in c                                    # /orphan only in sitemap
    assert "duplicate_title" in c                                # / and /products/gloves
    assert "sitemap_bad_lastmod" in c                            # 'yesterday'
    assert "hreflang_not_reciprocal" in c                        # / -> /hi/ but /hi/ lacks en-in return
    assert "robots_blocks_bot" not in c                          # home page open to all search bots
    assert "robots_blocks_training" in c                         # GPTBot


def test_audit_robots_verdicts_and_exit_code(audit):
    v = audit["robots"]["verdicts"]
    assert v["Googlebot"] and not v["GPTBot"] and v["OAI-SearchBot"]
    assert audit["_rc"] == 1                                     # a critical issue exists (noindex URL in sitemap)
    assert "| GPTBot | **NO** |" in audit["_md"]


def test_bot_access_detects_waf_challenge_and_robots(site, tmp_path):
    out = tmp_path / "b.json"
    rc = bot_access.main([site + "/products/gloves", "--bots", "Googlebot,Claude-SearchBot,PerplexityBot,GPTBot", "--json", str(out), "--pause", "0"])
    res = json.loads(out.read_text())[0]["bots"]
    assert res["Googlebot"]["problems"] == []
    assert any("Cloudflare 403" in p or "challenge" in p for p in res["Claude-SearchBot"]["problems"])
    assert "disallowed by robots.txt" in res["PerplexityBot"]["problems"]
    assert "disallowed by robots.txt" in res["GPTBot"]["problems"]
    assert rc == 1


def test_schema_validate_flags_bad_offer_values(site):
    import requests
    html = requests.get(site + "/products/gloves").text
    r = schema_validate.validate(site + "/products/gloves", html)
    msgs = " ".join(f["message"] for f in r["findings"])
    assert "price must be numeric" in msgs
    assert "ISO 4217" in msgs
    assert "availability should be a schema.org URL" in msgs
    assert "FAQ rich results no longer appear" in msgs
    assert "Invalid JSON-LD" in msgs
    assert r["errors"] >= 4


def test_schema_validate_clean_product_passes():
    obj = schema_generator.build("product", schema_generator.EXAMPLES["product"])
    html = f"<html><body><h1>{obj['name']}</h1><p>Price ₹499.00</p>{schema_generator.to_script(obj)}</body></html>"
    r = schema_validate.validate("https://www.example.com/p/gloves-m", html)
    assert r["errors"] == 0, r["findings"]
    assert r["types"]["Product"] == 1


@pytest.mark.parametrize("kind", sorted(schema_generator.BUILDERS))
def test_every_schema_type_builds_with_minimum_input(kind):
    data = schema_generator.EXAMPLES.get(kind) or {k: ("x" if k not in ("items", "questions", "thumbnails") else [])
                                                  for k in schema_generator.REQUIRED[kind]}
    if kind == "breadcrumb":
        data = schema_generator.EXAMPLES["breadcrumb"]
    if kind == "faq":
        data = {"questions": [{"q": "Do you deliver to Pune?", "a": "Yes, next working day."}]}
    if kind == "video":
        data = {"name": "Demo", "thumbnails": ["https://e.com/t.jpg"], "upload_date": "2026-01-01"}
    if kind == "event":
        data = {"name": "Expo", "start": "2026-12-01T10:00:00+05:30", "location": {"name": "Hall", "address": "Mumbai"}}
    obj = schema_generator.build(kind, data)
    assert obj["@context"] == "https://schema.org"
    json.dumps(obj)
    assert all(v not in (None, "", [], {}) for v in obj.values())


def test_schema_generator_rejects_missing_required():
    with pytest.raises(SystemExit):
        schema_generator.build("organization", {"name": "X"})


def test_generate_robots_policies_parse_as_intended():
    txt = generate.robots("visible-no-training", ["https://e.com/sitemap.xml"], [])
    r = RobotsTxt(txt)
    for bot in ("Googlebot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "bingbot"):
        assert r.can_fetch(bot, "https://e.com/p/x"), bot
        assert not r.can_fetch(bot, "https://e.com/cart"), bot
    for bot in ("GPTBot", "ClaudeBot", "Google-Extended", "CCBot"):
        assert not r.can_fetch(bot, "https://e.com/p/x"), bot
    assert r.sitemaps == ["https://e.com/sitemap.xml"]
    mv = RobotsTxt(generate.robots("max-visibility", [], ["/admin"]))
    assert mv.can_fetch("GPTBot", "https://e.com/") and not mv.can_fetch("GPTBot", "https://e.com/admin")
    assert not RobotsTxt(generate.robots("private", [], [])).can_fetch("Googlebot", "https://e.com/")


def test_generate_sitemap_splits_and_validates(tmp_path):
    rows = [(f"https://e.com/p/{i}", "2026-11-01") for i in range(50001)]
    files = generate.sitemap(rows, "https://e.com", tmp_path)
    assert set(files) == {"sitemap.xml", "sitemap-1.xml", "sitemap-2.xml"}
    kind, entries = parse_sitemap((tmp_path / "sitemap.xml").read_bytes())
    assert kind == "sitemapindex" and len(entries) == 2
    kind, entries = parse_sitemap((tmp_path / "sitemap-2.xml").read_bytes())
    assert kind == "urlset" and len(entries) == 1 and entries[0]["lastmod"] == "2026-11-01"
    with pytest.raises(SystemExit):
        generate.sitemap([("/relative", None)], "https://e.com", None)
    with pytest.raises(SystemExit):
        generate.sitemap([("https://e.com/a", "last tuesday")], "https://e.com", None)


def test_generate_meta_roundtrips_through_parser():
    head = generate.meta({"url": "https://e.com/a", "title": "Nitrile gloves – Example", "description": "Powder-free nitrile gloves in boxes of 100, delivered across Maharashtra within two working days.",
                          "image": "https://e.com/og.jpg", "alternates": {"en-in": "https://e.com/a", "x-default": "https://e.com/a"}})
    p = parse_page("https://e.com/a", f"<html lang='en'><head>{head}</head><body><h1>x</h1></body></html>")
    assert p.title == "Nitrile gloves – Example" and p.canonical == "https://e.com/a"
    assert p.viewport and p.og["og:image"] == "https://e.com/og.jpg" and "x-default" in p.hreflang
    assert not p.noindex


def test_generate_llms_txt_format():
    out = generate.llms_txt({"name": "Example", "summary": "Industrial supplies.", "sections": {"Docs": [{"title": "Shipping", "url": "https://e.com/shipping", "description": "Zones and times"}]}})
    assert out.startswith("# Example\n\n> Industrial supplies.") and "- [Shipping](https://e.com/shipping): Zones and times" in out


def test_indexnow_dry_run_and_host_guard(site, tmp_path):
    urls = tmp_path / "u.txt"
    urls.write_text("https://other.example/x\n")
    rc = subprocess.run([sys.executable, str(SCRIPTS / "indexnow.py"), "--host", "www.example.com", "--key", "abcdef12", "--urls", str(urls), "--dry-run"], capture_output=True, text=True)
    assert rc.returncode == 2 and "not on www.example.com" in rc.stderr
    import indexnow
    ok, msg = indexnow.check_key_file(site + "/key123456789.txt", "key123456789")
    assert ok, msg
    ok, msg = indexnow.check_key_file(site + "/key123456789.txt", "wrongkey99")
    assert not ok


@pytest.mark.parametrize("script", ["site_audit.py", "bot_access.py", "schema_validate.py", "generate.py", "schema_generator.py", "indexnow.py", "audit_content.py", "log_analyzer.py", "visibility_check.py"])
def test_cli_help(script):
    r = subprocess.run([sys.executable, str(SCRIPTS / script), "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "usage" in r.stdout.lower()


def test_orphans_not_reported_when_crawl_budget_hit(site, tmp_path):
    # Found live: a 40-page budget on a 337-URL site flagged unreached products as orphans.
    out = tmp_path / "small"
    site_audit.main([site + "/", "--delay", "0", "--max-pages", "2", "--out", str(out)])
    rep = json.loads(Path(str(out) + ".json").read_text())
    c = codes(rep)
    assert "orphan_page" not in c and "orphan_check_skipped" in c


def test_schema_rules_run_inside_crawl(audit):
    c = codes(audit, "/products/gloves")
    assert "schema_error" in c                         # bad price/currency/availability from schema_validate rules
    assert "jsonld_invalid" in c and "deprecated_rich_type" in c


def test_live_quarks_product_markup_regression():
    # Real Product JSON-LD seen on a live Wix-headless store (2026-11-29): price without currency, no image.
    html = """<html><body><h1>CMR Quick Dry Hand Dryer CM-108</h1><p>Price ₹9,700</p>
    <script type="application/ld+json">{"@context":"https://schema.org","@type":["Organization","OnlineStore"],"name":"Quarks","url":"https://q.example",
      "founder":{"@type":"Person","name":"A","sameAs":"https://www.linkedin.com/in/x"}}</script>
    <script type="application/ld+json">{"@context":"https://schema.org/","@type":"Product","name":"CMR Quick Dry Hand Dryer CM-108","brand":{"@type":"Brand","name":"CMR"},
      "offers":{"@type":"Offer","url":"https://q.example/p","price":"9700","availability":"https://schema.org/InStock"}}</script></body></html>"""
    r = schema_validate.validate("https://q.example/p", html)
    msgs = [f"{f['severity']}:{f['type']}:{f['message']}" for f in r["findings"]]
    assert any("Offer" in m and "priceCurrency" in m and m.startswith("error") for m in msgs)
    assert any("image" in m and "merchant listings" in m and m.startswith("error") for m in msgs)
    assert not any(":Person:" in m for m in msgs)  # nested founder is not a standalone profile


def test_report_groups_repeated_findings(audit):
    assert "| Pages |" in audit["_md"]


def test_ua_block_is_reported_as_ambiguous_not_proven(site):
    # FMEA #7: a WAF that verifies bots by IP blocks *spoofed* UAs; the real crawler may be fine.
    robots = RobotsTxt.fetch_for(site + "/")
    res = bot_access.check_url(site + "/products/gloves", ["Claude-SearchBot"], robots, pause=0)
    probs = " ".join(res["bots"]["Claude-SearchBot"]["problems"])
    assert probs                                     # still flagged - a real block must not be hidden
    assert "spoof" in probs and ("logs" in probs or "verify" in probs)
