#!/usr/bin/env python3
"""One-command visibility check: the default first step of the skill.

Runs, in the order that avoids tripping rate limits:
  1. bot_access on the home page + up to 2 sitemap samples (live mode only)
  2. site_audit (robots.txt, sitemaps, crawl, indexability, schema, soft-404, host variants)
Then writes to --out (default ./seo-report):
  GATE-REPORT.md  automated gates scored PASS/FAIL/UNKNOWN/N/A with evidence; human-judged gates stay UNKNOWN
  TOP-FIXES.md    top findings grouped by template, each with a fix hint and the reference to read
  visibility.json everything, machine-readable (site_audit.json/.md are written alongside)
Exit code 1 if any finding is at or above --fail-on (default: critical) - usable as a CI gate.

Live site:      python scripts/visibility_check.py https://www.example.com/
Local preview:  python scripts/visibility_check.py http://localhost:4321/ --site-url https://www.example.com
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot_access  # noqa: E402
import site_audit  # noqa: E402
from seo_lib import BOTS, RobotsTxt, fetch, normalize_url, parse_sitemap  # noqa: E402

SEARCH_BOTS = [k for k, v in BOTS.items() if v["role"] in ("search", "user-fetch")]

AUTO_GATES = {"G1": "Discovery", "G2": "Retrieval / access", "G3": "Indexability & metadata",
              "G5": "Trust & entity (structured data part)", "G10": "Release integrity (host/soft-404 part)"}
HUMAN_GATES = {"G0": ("Business alignment", "fill BUSINESS.md (templates/)"),
               "G4": ("Answerability", "map priority queries to URLs + required facts in QUERY-MAP.csv"),
               "G6": ("Intent & quality", "review pages for distinct, non-commodity value"),
               "G7": ("Experience & actionability", "Core Web Vitals (--psi with PSI_API_KEY) + test the conversion flow"),
               "G8": ("Distribution", "Merchant Center / Business Profile / marketplaces consistency"),
               "G9": ("Measurement", "Search Console, Bing Webmaster Tools (AI Performance), GA4 AI channel, prompt suite")}

# Findings whose severity depends on intent the tool can't know: a gate can't PASS until a human confirms them.
NEEDS_CONFIRMATION = {"noindex", "noindex_for_bot", "nosnippet", "cross_domain_canonical"}

HINTS = {
    "noindex": ("Remove noindex (meta robots / X-Robots-Tag) from pages that should rank", "technical-seo.md §3"),
    "noindex_for_bot": ("Remove the bot-specific noindex directive", "technical-seo.md §3"),
    "sitemap_url_noindex": ("Keep only indexable canonical 200 URLs in the sitemap", "technical-seo.md §5"),
    "sitemap_url_redirects": ("List final URLs in the sitemap, not redirecting ones", "technical-seo.md §5"),
    "sitemap_url_not_canonical": ("List canonical URLs only in the sitemap", "technical-seo.md §5"),
    "no_sitemap_urls": ("Publish /sitemap.xml and reference it in robots.txt", "technical-seo.md §5"),
    "sitemap_unreachable": ("Make the sitemap URL listed in robots.txt return 200 (or fix the Sitemap: line)", "technical-seo.md §5"),
    "sitemap_invalid": ("Serve a valid urlset/sitemapindex XML", "technical-seo.md §5"),
    "robots_no_sitemap": ("Add 'Sitemap: https://<host>/sitemap.xml' to robots.txt", "technical-seo.md §4"),
    "nosnippet": ("Remove nosnippet unless you mean to hide text from snippets and AI features", "ai-crawlers.md §7"),
    "no_lang": ("Set <html lang>", "technical-seo.md §3"),
    "no_viewport": ("Add the viewport meta tag", "technical-seo.md §3"),
    "temporary_redirect": ("Use 301/308 for permanent moves", "technical-seo.md §2"),
    "multiple_h1": ("Use one H1 per page", "technical-seo.md §3"),
    "img_no_alt": ("Add descriptive alt text (empty alt for decorative images)", "media.md"),
    "schema_warning": ("Add the recommended structured-data property if the value is on the page", "schema-catalog.md"),
    "short_title": ("Write a more descriptive title", "technical-seo.md §3"),
    "duplicate_description": ("Make meta descriptions unique per page", "technical-seo.md §3"),
    "robots_blocks_bot": ("Allow the search/answer bots in robots.txt (generate.py robots)", "ai-crawlers.md §2"),
    "robots_5xx": ("Make /robots.txt return 200 reliably", "technical-seo.md §4"),
    "thin_content": ("Add substantive, specific content (facts, specs, proof) or merge the page", "content-answerability.md"),
    "thin_raw_html": ("Server-render main content (SSR/SSG); AI fetchers don't run JS", "technical-seo.md §6"),
    "js_dependent_content": ("Server-render main content (SSR/SSG)", "technical-seo.md §6"),
    "multiple_canonicals": ("Output exactly one canonical per page", "technical-seo.md §3"),
    "no_canonical": ("Add a self-referencing absolute canonical", "technical-seo.md §3"),
    "canonical_target_bad": ("Point canonicals at 200, non-redirecting URLs", "technical-seo.md §3"),
    "cross_domain_canonical": ("Canonical points to another host - intended? (on localhost use --site-url)", "technical-seo.md §3"),
    "no_title": ("Add a unique descriptive <title>", "technical-seo.md §3"),
    "duplicate_title": ("Make titles unique per page (template variable)", "technical-seo.md §3"),
    "no_meta_description": ("Add a unique meta description", "technical-seo.md §3"),
    "no_h1": ("Render one H1 in the HTML", "technical-seo.md §3"),
    "schema_error": ("Fix required structured-data properties so markup matches the page", "schema-catalog.md"),
    "jsonld_invalid": ("Fix the JSON-LD syntax", "schema-catalog.md"),
    "soft_404": ("Return a real 404/410 status for missing pages", "technical-seo.md §2"),
    "host_variant_not_redirected": ("301 every http/www variant to the canonical host", "technical-seo.md §2"),
    "redirect_chain": ("Redirect in one hop; update internal links", "technical-seo.md §2"),
    "hreflang_not_reciprocal": ("Make hreflang sets reciprocal and self-referencing", "local-international.md"),
    "bad_hreflang_code": ("Use ISO 639-1 language (+ ISO 3166 region) codes", "local-international.md"),
    "html_over_2mb": ("Shrink HTML below 2 MB (inline assets, mega-menus)", "technical-seo.md §2"),
    "possible_prompt_injection": ("Investigate: text addressed to AI agents - possible compromise", "SKILL.md core rules"),
    "crawl_trap_suspected": ("Control faceted/calendar URLs (robots.txt or canonical+noindex)", "technical-seo.md §7"),
    "orphan_page": ("Link the page from navigation/hubs, or drop it from the sitemap", "technical-seo.md §7"),
    "http_404": ("Fix or remove links to missing pages", "technical-seo.md §2"),
}


def sample_urls(home: str, site_url: str | None, n: int = 2) -> list[str]:
    f = fetch(normalize_url("/sitemap.xml", home), retries=0)
    if f.status != 200:
        return []
    kind, entries = parse_sitemap(f.body)
    if kind == "sitemapindex" and entries:
        g = fetch(entries[0]["loc"], retries=0)
        entries = parse_sitemap(g.body)[1] if g.status == 200 else []
    locs = [e["loc"] for e in entries if normalize_url(e["loc"]) != normalize_url(home)]
    return locs[:n]


def score_gates(rep: dict, dev_mode: bool, bot_results: list) -> dict:
    gates = {}
    inconclusive = bool(rep.get("inconclusive"))
    for g, name in AUTO_GATES.items():
        if g == "G10" and dev_mode:
            gates[g] = {"name": name, "status": "N/A", "evidence": "dev mode: live host checks skipped - re-run on the deployed URL"}
            continue
        blockers = [i for i in rep["issues"] if i["gate"] == g and i["severity"] in ("critical", "high")]
        if g == "G2":
            blockers += [{"severity": "high", "code": "bot_access", "url": b["url"], "message": "; ".join(p for r in b["bots"].values() for p in r.get("problems", []))[:160]}
                         for b in bot_results if not b.get("inconclusive")
                         and any(r.get("problems") and r.get("role") in ("search", "user-fetch") for r in b["bots"].values())]
        confirm = [i for i in rep["issues"] if i["gate"] == g and i["code"] in NEEDS_CONFIRMATION and i["severity"] == "medium"]
        if blockers:
            codes = sorted({b["code"] for b in blockers})
            gates[g] = {"name": name, "status": "FAIL", "evidence": f"{len(blockers)} critical/high: {', '.join(codes)}"}
        elif confirm:
            urls = ", ".join(sorted({i["url"] for i in confirm})[:3])
            gates[g] = {"name": name, "status": "UNKNOWN", "evidence": f"confirm these are intended: {', '.join(sorted({i['code'] for i in confirm}))} on {urls}"}
        elif inconclusive:
            gates[g] = {"name": name, "status": "UNKNOWN", "evidence": "audit inconclusive (rate-limited) - re-run slower"}
        else:
            gates[g] = {"name": name, "status": "PASS", "evidence": f"{rep['pages_crawled']} pages checked, no critical/high findings"}
    for g, (name, needs) in HUMAN_GATES.items():
        gates[g] = {"name": name, "status": "UNKNOWN", "evidence": f"needs a human/dashboard: {needs}"}
    return dict(sorted(gates.items(), key=lambda kv: int(kv[0][1:])))


def top_fixes(rep: dict, limit: int = 10) -> list[dict]:
    groups: dict = {}
    for i in rep["issues"]:
        if i["severity"] == "info":
            continue
        k = (i["severity"], i["code"], i["message"] if i["code"] in ("schema_error", "schema_warning") else "")
        groups.setdefault(k, []).append(i["url"])
    order = site_audit.SEV_ORDER
    rows = []
    for (sev, code, msg), urls in sorted(groups.items(), key=lambda kv: (order[kv[0][0]], -len(kv[1]))):
        hint, ref = HINTS.get(code, ("See the finding detail", "gates.md"))
        rows.append({"severity": sev, "code": code, "detail": msg, "pages": len(urls), "examples": [u for u in urls[:3] if u],
                     "fix": hint, "reference": f"references/{ref}" if not ref.startswith("SKILL") else ref})
    return rows[:limit]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Home URL (live site, or local preview with --site-url)")
    ap.add_argument("--site-url", help="Production origin when auditing a local/preview server")
    ap.add_argument("--out", default="seo-report")
    ap.add_argument("--max-pages", type=int, default=100)
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds between crawl requests (live sites: be polite)")
    ap.add_argument("--bot-pause", type=float, default=2.0)
    ap.add_argument("--compare-rendered", action="store_true")
    ap.add_argument("--psi", action="store_true")
    ap.add_argument("--fail-on", choices=list(site_audit.SEV_ORDER), default="critical")
    a = ap.parse_args(argv)
    home = normalize_url(a.url)
    if not home:
        ap.error("url must be http(s)")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = bool(a.site_url)

    # 1. bot access first (before the crawl spends any rate-limit budget); meaningless on localhost
    bots = []
    if not dev:
        robots = RobotsTxt.fetch_for(home)
        for u in [home] + sample_urls(home, a.site_url):
            bots.append(bot_access.check_url(u, SEARCH_BOTS, robots, pause=a.bot_pause))

    # 2. full audit
    sa = [home, "--max-pages", str(a.max_pages), "--delay", str(a.delay), "--out", str(out / "site_audit")]
    if a.site_url:
        sa += ["--site-url", a.site_url]
    if a.compare_rendered:
        sa.append("--compare-rendered")
    if a.psi:
        sa.append("--psi")
    site_audit.main(sa)
    rep = json.loads((out / "site_audit.json").read_text())

    gates = score_gates(rep, dev, bots)
    fixes = top_fixes(rep)
    data = {"url": home, "site_url": a.site_url, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "inconclusive": rep.get("inconclusive"), "summary": rep["summary"], "gates": gates, "top_fixes": fixes,
            "bot_access": bots}
    (out / "visibility.json").write_text(json.dumps(data, indent=2))

    mode = f"dev/preview of {a.site_url}" if dev else "live"
    g = [f"# GATE-REPORT (automated draft) - {home}", "", f"Mode: {mode}. Generated {data['generated']}. "
         f"Pages: {rep['pages_crawled']}. Findings: " + ", ".join(f"{k} {v}" for k, v in rep["summary"].items()), ""]
    if rep.get("inconclusive"):
        g += [f"> **INCONCLUSIVE:** {rep['inconclusive']}", ""]
    g += ["UNKNOWN is not PASS. Human-judged gates stay UNKNOWN until someone records evidence (references/gates.md).", "",
          "| Gate | Name | Status | Evidence |", "|---|---|---|---|"]
    g += [f"| {k} | {v['name']} | **{v['status']}** | {v['evidence']} |" for k, v in gates.items()]
    if bots:
        g += ["", "## Bot access (search & user-fetch bots)", ""]
        for b in bots:
            if b.get("inconclusive"):
                g.append(f"- {b['url']}: INCONCLUSIVE - {b['inconclusive']}")
            else:
                bad = {n: r["problems"] for n, r in b["bots"].items() if r.get("problems")}
                g.append(f"- {b['url']}: " + ("all bots OK" if not bad else "; ".join(f"{n}: {', '.join(p)}" for n, p in bad.items())))
    (out / "GATE-REPORT.md").write_text("\n".join(g) + "\n")

    t = [f"# TOP-FIXES - {home}", "", "Highest-impact first. One row = usually one template/code fix.", "",
         "| # | Severity | Finding | Pages | Fix | Read |", "|---|---|---|---|---|---|"]
    for n, f in enumerate(fixes, 1):
        label = f["code"] + (f": {f['detail']}" if f["detail"] else "")
        t.append(f"| {n} | {f['severity']} | {label.replace('|', '/')} | {f['pages']} | {f['fix']} | `{f['reference']}` |")
    if not fixes:
        t.append("| - | - | No critical/high/medium/low findings | - | - | - |")
    (out / "TOP-FIXES.md").write_text("\n".join(t) + "\n")

    print((out / "GATE-REPORT.md").read_text())
    print((out / "TOP-FIXES.md").read_text())
    print(f"Reports in {out}/ (GATE-REPORT.md, TOP-FIXES.md, visibility.json, site_audit.md)")
    th = site_audit.SEV_ORDER[a.fail_on]
    return 1 if any(site_audit.SEV_ORDER[i["severity"]] <= th for i in rep["issues"]) else 0


if __name__ == "__main__":
    sys.exit(main())
