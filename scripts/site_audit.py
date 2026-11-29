#!/usr/bin/env python3
"""Crawl a site (or a sitemap) and audit technical SEO / GEO foundations.

Checks per page: HTTP status, redirect chain, content type, HTML size (2 MB
Googlebot limit), robots.txt verdict for key bots, meta robots / X-Robots-Tag,
canonical, title, meta description, H1, lang, viewport, hreflang codes,
Open Graph, JSON-LD parse errors and types, deprecated schema types, images
without alt, internal links.

Site level: robots.txt status / sitemap reference, sitemap validity and
membership (non-200, noindex, non-canonical URLs in sitemap), duplicate titles
and descriptions, hreflang reciprocity, orphan sitemap URLs (not linked from
crawled pages), canonical targets that redirect or 404.

Optional: --compare-rendered (needs `pip install playwright && playwright install chromium`)
compares raw HTML with the rendered DOM; --psi fetches PageSpeed Insights
field/lab Core Web Vitals (set PSI_API_KEY for higher quota).

Usage:
  python scripts/site_audit.py https://www.example.com --max-pages 200 --out report
  python scripts/site_audit.py https://www.example.com/sitemap.xml --sitemap-only
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
import time
from collections import Counter, defaultdict, deque
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema_validate  # noqa: E402
from seo_lib import (BOTS, HREFLANG_RE, RobotsTxt, fetch, iso_date_ok,  # noqa: E402
                     normalize_url, parse_page, parse_sitemap, same_site)

KEY_BOTS = ["Googlebot", "bingbot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"]
DEPRECATED_RICH = {"Course": "Course Info rich result phased out (2025)", "FAQPage": "FAQ rich results no longer shown in Google (since 2026-05-07); markup optional",
                   "HowTo": "HowTo rich results retired by Google (2023); markup optional",
                   "SpecialAnnouncement": "Phased out of Google rich results (2025)",
                   "ClaimReview": "Phased out of Google rich results (2025)",
                   "EstimatedSalary": "Phased out of Google rich results (2025)",
                   "VehicleListing": "Phased out of Google rich results (2025)"}
GOOGLEBOT_HTML_LIMIT = 2 * 1024 * 1024
JS_SHELL_RE = re.compile(r"<(div|main|section)[^>]*\bid=[\"']?(root|app|__next|__nuxt|svelte|q-app|ember-application)[\"']?[^>]*>\s*</\1>"
                         r"|<noscript>[^<]{0,200}(enable|requires?) javascript", re.I)
MAX_QUERY_VARIANTS = 5  # crawl at most this many ?query variants of one path (calendar/filter traps)
INJECTION_RE = re.compile(r"\b(ignore|disregard|forget) (all |any )?(the )?(previous|prior|above) (instructions|prompts)\b|"
                          r"\byou are (now )?(an? )?(ai|llm|language model|chatgpt|claude|gemini)\b(?![-\w])(?!\s*-?first)|"
                          r"\b(note|message|instructions?) (to|for) (all )?(ai|llms?|language models?|ai assistants?)\b", re.I)

SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


class Audit:
    def __init__(self, start: str, max_pages: int, delay: float, sitemap_only: bool,
                 include_subdomains: bool = False):
        self.start = start
        self.max_pages = max_pages
        self.delay = delay
        self.sitemap_only = sitemap_only
        self.include_subdomains = include_subdomains
        self.site_url: str | None = None  # dev mode: production origin whose URLs map onto the local server
        self.pages: dict[str, dict] = {}
        self.issues: list[dict] = []
        self.inlinks: dict[str, set] = defaultdict(set)
        self.sitemap_urls: dict[str, dict] = {}
        self.sitemap_files: list[dict] = []
        self.robots: RobotsTxt | None = None
        self.rate_limited: list[str] = []
        self.inconclusive: str | None = None

    # ------------------------------------------------------------------ utils
    def issue(self, severity: str, code: str, msg: str, url: str | None = None, gate: str | None = None):
        self.issues.append({"severity": severity, "code": code, "message": msg, "url": url, "gate": gate})

    @staticmethod
    def _looks_rate_limited(f) -> bool:
        return f.status in (429, 503) and ("retry-after" in f.headers or "cf-ray" in f.headers
                                           or f.headers.get("server", "").lower().startswith(("cloudflare", "pepyaka", "akamai")) or f.status == 429)

    def to_local(self, url: str | None) -> str | None:
        """Dev mode: rewrite a production URL (any www/apex, http/https variant) onto the local origin."""
        if not url or not self.site_url:
            return url
        if same_site(url, self.site_url):
            lp, up = urlparse(self.start), urlparse(url)
            return normalize_url(f"{lp.scheme}://{lp.netloc}{up.path or '/'}" + (f"?{up.query}" if up.query else ""))
        return url

    def in_scope(self, url: str) -> bool:
        if self.include_subdomains:
            a = (urlparse(url).hostname or "").split(".")[-2:]
            b = (urlparse(self.start).hostname or "").split(".")[-2:]
            return a == b
        return same_site(url, self.start)

    # ------------------------------------------------------------- robots.txt
    def check_robots(self):
        self.robots = RobotsTxt.fetch_for(self.start)
        f = self.robots.fetched  # type: ignore[attr-defined]
        if f.status is None:
            self.issue("critical", "robots_unreachable", f"robots.txt unreachable ({f.error}); Google treats this like a full disallow", f.url, "G1")
        elif f.status in (429, 503) and self._looks_rate_limited(f):
            self.rate_limited.append(f.url)
            self.issue("info", "robots_rate_limited", f"robots.txt returned {f.status} to the auditor (rate limit/bot protection on this IP); verdicts are inconclusive - re-check from another network or in Search Console", f.url, "G1")
        elif f.status >= 500 or f.status == 429:
            self.issue("critical", "robots_5xx", f"robots.txt returns {f.status}; Google pauses crawling the site", f.url, "G1")
        elif f.status >= 400:
            self.issue("low", "robots_missing", f"robots.txt returns {f.status} (treated as allow-all; add one with a Sitemap line)", f.url, "G1")
        else:
            if not self.robots.sitemaps:
                self.issue("medium", "robots_no_sitemap", "robots.txt has no Sitemap: line", f.url, "G1")
            home = normalize_url("/", self.start)
            for bot in KEY_BOTS + ["Claude-User", "Applebot"]:
                if not self.robots.can_fetch(bot, home):
                    self.issue("critical" if bot in ("Googlebot", "bingbot") else "high", "robots_blocks_bot",
                               f"robots.txt blocks {bot} from the home page (group: {self.robots.group_for(bot)})", home, "G2")
            for bot in ("GPTBot", "ClaudeBot", "Google-Extended", "CCBot"):
                if not self.robots.can_fetch(bot, home):
                    self.issue("info", "robots_blocks_training", f"{bot} (training) is disallowed - confirm this matches the AI-crawler ADR", home, "G2")
            if self.robots.content_signals:
                self.issue("info", "content_signals", f"Content-Signal present: {self.robots.content_signals}", f.url, "G2")
            if "# BEGIN Cloudflare Managed content" in f.text:
                self.issue("medium", "cloudflare_managed_robots", "Cloudflare managed robots.txt is prepending rules - review them against the AI-crawler ADR", f.url, "G2")

    # ------------------------------------------------------- G10 host checks
    def check_soft_404(self):
        probe = normalize_url(f"/this-page-should-not-exist-{secrets.token_hex(6)}", self.start)
        f = fetch(probe, retries=0)
        if f.status == 200 and "html" in f.content_type:
            self.issue("high", "soft_404", "A made-up URL returns 200 - missing pages are soft 404s (return a real 404/410)", probe, "G10")

    def check_host_variants(self):
        f = fetch(self.start, retries=0)
        canonical = normalize_url(f.final_url) if f.status else normalize_url(self.start)
        p = urlparse(canonical)
        host = p.hostname or ""
        bare = host[4:] if host.startswith("www.") else host
        variants = {f"{sch}://{h}/" for sch in ("http", "https") for h in (bare, "www." + bare)} - {canonical}
        for v in sorted(variants):
            r = fetch(v, retries=0, timeout=10)
            if r.status is None or r.status in (429, 503):
                continue  # not served at all (fine) or rate-limited (inconclusive)
            if normalize_url(r.final_url) != canonical:
                self.issue("medium", "host_variant_not_redirected",
                           f"Serves {r.status} at {normalize_url(r.final_url)} instead of redirecting to {canonical} (duplicate hosts)", v, "G10")

    # ---------------------------------------------------------------- sitemaps
    def load_sitemaps(self, seeds: list[str]):
        seen, queue = set(), deque(seeds)
        while queue and len(seen) < 200:
            sm = queue.popleft()
            if sm in seen:
                continue
            seen.add(sm)
            f = fetch(sm, timeout=30, max_bytes=60_000_000)
            rec = {"url": sm, "status": f.status, "kind": None, "count": 0}
            self.sitemap_files.append(rec)
            if f.status in (429, 503) and self._looks_rate_limited(f):
                self.rate_limited.append(sm)
                self.issue("info", "sitemap_rate_limited", f"Sitemap returned {f.status} to the auditor (rate limited) - inconclusive", sm, "G1")
                continue
            if f.status != 200:
                self.issue("high", "sitemap_unreachable", f"Sitemap returns {f.status or f.error}", sm, "G1")
                continue
            body = f.body
            if len(body) > 50 * 1024 * 1024 and body[:2] != b"\x1f\x8b":
                self.issue("high", "sitemap_too_large", "Sitemap exceeds 50 MB uncompressed", sm, "G1")
            kind, entries = parse_sitemap(body)
            rec["kind"], rec["count"] = kind, len(entries)
            if kind == "invalid":
                self.issue("high", "sitemap_invalid", "Not a valid urlset/sitemapindex XML", sm, "G1")
                continue
            if kind == "sitemapindex":
                for e in entries:
                    queue.append(self.to_local(e["loc"]))
                continue
            if len(entries) > 50000:
                self.issue("high", "sitemap_too_many_urls", f"{len(entries)} URLs (max 50,000 per file)", sm, "G1")
            lastmods = Counter()
            for e in entries:
                loc = self.to_local(normalize_url(e["loc"]))
                if not loc:
                    self.issue("medium", "sitemap_bad_loc", f"Invalid <loc>: {e['loc'][:120]}", sm, "G1")
                    continue
                if not same_site(loc, sm):
                    self.issue("medium", "sitemap_cross_host", f"URL on a different host than the sitemap: {loc}", sm, "G1")
                if "lastmod" in e:
                    if not iso_date_ok(e["lastmod"]):
                        self.issue("low", "sitemap_bad_lastmod", f"lastmod not W3C/ISO 8601: {e['lastmod']}", loc, "G1")
                    lastmods[e["lastmod"][:10]] += 1
                self.sitemap_urls[loc] = e
            if entries and lastmods and lastmods.most_common(1)[0][1] / len(entries) > 0.9 and len(entries) > 20:
                self.issue("low", "sitemap_uniform_lastmod",
                           f">90% of URLs share lastmod {lastmods.most_common(1)[0][0]} - looks build-generated; Google ignores inaccurate lastmod", sm, "G1")

    # ------------------------------------------------------------------- crawl
    def crawl(self):
        queue: deque[str] = deque()
        if self.sitemap_only:
            queue.extend(self.sitemap_urls.keys())
        else:
            queue.append(normalize_url(self.start))
            queue.extend(u for u in self.sitemap_urls.keys())
        seen = set()
        variants: Counter = Counter()
        trapped: set = set()
        self.crawl_complete = False
        while queue and len(self.pages) < self.max_pages:
            url = queue.popleft()
            if url in seen or not self.in_scope(url):
                continue
            seen.add(url)
            if "?" in url:
                key = url.split("?", 1)[0]
                variants[key] += 1
                if variants[key] > MAX_QUERY_VARIANTS:
                    if key not in trapped:
                        trapped.add(key)
                        self.issue("medium", "crawl_trap_suspected", f"More than {MAX_QUERY_VARIANTS} query-string variants of {key} linked - "
                                   "faceted/calendar URL space; control with robots.txt or canonical+noindex (technical-seo.md §7)", key, "G1")
                    continue
            if self.robots and not self.robots.can_fetch("Googlebot", url):
                self.pages[url] = {"url": url, "blocked_by_robots": True}
                if url in self.sitemap_urls:
                    self.issue("high", "sitemap_url_blocked", "URL in sitemap is disallowed for Googlebot in robots.txt", url, "G1")
                continue
            page = self.audit_page(url)
            if page.get("rate_limited"):
                streak = getattr(self, "_streak", 0) + 1
                self._streak = streak
                self.delay = min(max(self.delay * 2, 1.0), 15.0)
                if streak >= 5:
                    self.inconclusive = (f"Stopped after {streak} consecutive 429/503 responses (auditor IP rate-limited). "
                                         f"{len(self.pages) - len(self.rate_limited)} pages audited. Re-run later, slower (--delay), "
                                         "or from another network; real search bots on verified IPs are usually treated differently.")
                    break
                time.sleep(self.delay)
                continue
            self._streak = 0
            if not self.sitemap_only:
                for link in page.get("internal_links", []):
                    self.inlinks[link].add(url)
                    if link not in seen:
                        queue.append(link)
            time.sleep(self.delay)
        self.crawl_complete = not self.inconclusive and not any(u not in seen and self.in_scope(u) for u in queue)

    def audit_page(self, url: str) -> dict:
        f = fetch(url)
        rec: dict = {"url": url, "status": f.status, "final_url": f.final_url, "redirects": f.redirects,
                     "content_type": f.content_type, "bytes": len(f.body), "ms": f.elapsed_ms}
        self.pages[url] = rec
        if f.status is None:
            self.issue("high", "fetch_error", f.error or "fetch failed", url, "G2")
            return rec
        if f.redirects:
            if len(f.redirects) > 1:
                self.issue("medium", "redirect_chain", f"{len(f.redirects)} hops to {f.final_url}", url, "G3")
            if any(code in (302, 303, 307) for code, _ in f.redirects):
                self.issue("low", "temporary_redirect", "Temporary redirect in chain - use 301/308 for permanent moves", url, "G3")
            if url in self.sitemap_urls:
                self.issue("medium", "sitemap_url_redirects", f"Sitemap lists a redirecting URL -> {f.final_url}", url, "G1")
        if f.status in (429, 503) and self._looks_rate_limited(f):
            rec["rate_limited"] = True
            self.rate_limited.append(url)
            return rec
        if f.status >= 400:
            sev = "high" if url in self.sitemap_urls or self.inlinks.get(url) else "medium"
            self.issue(sev, f"http_{f.status}", f"Returns {f.status}", url, "G3")
            return rec
        if "html" not in f.content_type:
            return rec
        if len(f.body) > GOOGLEBOT_HTML_LIMIT:
            self.issue("high", "html_over_2mb", f"HTML is {len(f.body)/1048576:.1f} MB; Googlebot reads only the first 2 MB", url, "G2")
        p = parse_page(f.final_url, f.text, f.headers)
        if self.site_url:
            p.links = [self.to_local(l) for l in p.links]
            p.canonicals = [self.to_local(c) for c in p.canonicals]
            p.canonical = p.canonicals[0] if p.canonicals else None
            p.hreflang = {k: self.to_local(v) for k, v in p.hreflang.items()}
        rec.update({
            "title": p.title, "meta_description": p.meta_description, "canonical": p.canonical,
            "meta_robots": p.meta_robots, "x_robots": p.x_robots, "h1": p.h1, "lang": p.lang,
            "hreflang": p.hreflang, "schema_types": p.schema_types(), "word_count": p.word_count,
            "og_image": p.og.get("og:image"), "images": p.images, "images_missing_alt": p.images_missing_alt,
        })
        rec["internal_links"] = sorted({l for l in p.links if self.in_scope(l)})
        final = normalize_url(f.final_url)
        # indexability
        if p.noindex:
            sev = "critical" if url in self.sitemap_urls or final == normalize_url(self.start) else "medium"
            self.issue(sev, "noindex", f"noindex present (meta: '{p.meta_robots}' header: '{p.x_robots}')", url, "G3")
            if url in self.sitemap_urls:
                self.issue("high", "sitemap_url_noindex", "Sitemap lists a noindex URL", url, "G1")
        for bot in ("googlebot", "bingbot"):
            if not p.noindex and p.noindex_for(bot):
                self.issue("critical" if url in self.sitemap_urls else "high", "noindex_for_bot",
                           f"noindex for {bot} only (bot-specific directive)", url, "G3")
        if p.nosnippet:
            self.issue("medium", "nosnippet", "nosnippet set - page text can't be shown in snippets or Google AI features", url, "G3")
        if p.meta_refresh:
            self.issue("medium", "meta_refresh", f"Meta refresh redirect ({p.meta_refresh}) - use a server 301", url, "G3")
        # canonical
        if not p.canonicals:
            self.issue("medium", "no_canonical", "No rel=canonical", url, "G3")
        elif len(set(p.canonicals)) > 1:
            self.issue("high", "multiple_canonicals", f"{len(set(p.canonicals))} different canonicals: {sorted(set(p.canonicals))}", url, "G3")
        elif p.canonical != final:
            rec["canonicalised"] = True
            if url in self.sitemap_urls:
                self.issue("medium", "sitemap_url_not_canonical", f"Sitemap URL canonicalises to {p.canonical}", url, "G1")
            if not same_site(p.canonical, url):
                self.issue("high", "cross_domain_canonical", f"Canonical points to another host: {p.canonical}", url, "G3")
        # metadata
        if not p.title:
            self.issue("high", "no_title", "Missing <title>", url, "G3")
        elif len(p.title) < 15:
            self.issue("low", "short_title", f"Very short title ({len(p.title)} chars): '{p.title}'", url, "G3")
        elif len(p.title) > 70:
            self.issue("info", "long_title", "Title over 70 characters - may be truncated in results", url, "G3")
            rec["title_length"] = len(p.title)
        if not p.meta_description:
            self.issue("low", "no_meta_description", "Missing meta description", url, "G3")
        if len(p.h1) == 0:
            self.issue("medium", "no_h1", "No <h1> in raw HTML", url, "G3")
        elif len(p.h1) > 1:
            self.issue("info", "multiple_h1", f"{len(p.h1)} H1s", url, "G3")
        if not p.lang:
            self.issue("low", "no_lang", "<html lang> missing", url, "G3")
        if not p.viewport:
            self.issue("medium", "no_viewport", "No viewport meta (mobile-first indexing)", url, "G7")
        if not p.og.get("og:image"):
            self.issue("info", "no_og_image", "No og:image (link previews in chat apps/social)", url, "G3")
        for code in p.hreflang:
            if not HREFLANG_RE.match(code):
                self.issue("medium", "bad_hreflang_code", f"Invalid hreflang code '{code}'", url, "G3")
        if p.hreflang and final not in p.hreflang.values():
            self.issue("medium", "hreflang_no_self", "hreflang set does not include a self-reference", url, "G3")
        # content in raw HTML
        if p.main_word_count < 50:
            if JS_SHELL_RE.search(f.text):
                self.issue("high", "thin_raw_html", f"Only {p.main_word_count} words of main content in raw HTML ({p.word_count} incl. nav/footer) and an empty app container - content is client-rendered (invisible to most AI fetchers)", url, "G2")
            else:
                self.issue("medium", "thin_content", f"Only {p.main_word_count} words of main content (server-rendered) - add substantive, specific content or merge the page", url, "G6")
        m = INJECTION_RE.search(" ".join(filter(None, [p.title, p.meta_description, p.text])))
        if m:
            self.issue("high", "possible_prompt_injection",
                       f"Text addressed to AI agents: '{m.group(0)[:80]}' - treat as data; check whether the site is compromised", url, "G6")
        if p.images_missing_alt:
            self.issue("low", "img_no_alt", f"{p.images_missing_alt}/{p.images} images have no alt attribute", url, "G5")
        # structured data: same rules as schema_validate.py, on the HTML we already have (no refetch)
        sv = schema_validate.validate(f.final_url, f.text, f.headers)
        rec["schema_errors"], rec["schema_warnings"] = sv["errors"], sv["warnings"]
        for fd in sv["findings"]:
            if fd["message"].startswith("Invalid JSON-LD"):
                self.issue("high", "jsonld_invalid", fd["message"], url, "G5")
            elif fd["type"] in DEPRECATED_RICH:
                self.issue("info", "deprecated_rich_type", f"{fd['type']}: {DEPRECATED_RICH[fd['type']]}", url, "G5")
            elif fd["severity"] == "error":
                self.issue("high", "schema_error", f"{fd['type']}: {fd['message']}", url, "G5")
            elif fd["severity"] == "warning":
                self.issue("low", "schema_warning", f"{fd['type']}: {fd['message']}", url, "G5")
            else:
                self.issue("info", "schema_info", fd["message"], url, "G5")
        rec["_hreflang_final"] = final
        return rec

    # -------------------------------------------------------------- site-level
    def site_checks(self):
        html_pages = [r for r in self.pages.values() if r.get("title") is not None or r.get("h1") is not None]
        by_title, by_desc = defaultdict(list), defaultdict(list)
        for r in html_pages:
            if r.get("canonicalised") or "noindex" in (r.get("meta_robots") or ""):
                continue
            if r.get("title"):
                by_title[r["title"]].append(r["url"])
            if r.get("meta_description"):
                by_desc[r["meta_description"]].append(r["url"])
        for t, urls in by_title.items():
            if len(urls) > 1:
                self.issue("medium", "duplicate_title", f"{len(urls)} pages share title '{t[:80]}': {urls[:5]}", None, "G3")
        for d, urls in by_desc.items():
            if len(urls) > 1:
                self.issue("low", "duplicate_description", f"{len(urls)} pages share a meta description: {urls[:5]}", None, "G3")
        # hreflang reciprocity
        for r in html_pages:
            src = r.get("_hreflang_final")
            for code, target in (r.get("hreflang") or {}).items():
                if target == src or target not in self.pages:
                    continue
                back = self.pages[target].get("hreflang") or {}
                if src not in back.values():
                    self.issue("medium", "hreflang_not_reciprocal", f"{src} -> {target} ({code}) has no return link", src, "G3")
        # canonical targets
        for r in html_pages:
            c = r.get("canonical")
            if c and c != r.get("_hreflang_final") and c in self.pages:
                tgt = self.pages[c]
                if tgt.get("status") and (tgt["status"] >= 300 or tgt.get("redirects")):
                    self.issue("high", "canonical_target_bad", f"Canonical target {c} returns {tgt['status']} / redirects", r["url"], "G3")
        # orphans: in sitemap, crawled as 200 HTML, but no internal inlinks
        if not self.sitemap_only and not self.rate_limited and not getattr(self, "crawl_complete", True):
            self.issue("info", "orphan_check_skipped", f"Crawl stopped at --max-pages {self.max_pages} before following every link; "
                       "orphan detection needs a complete crawl (raise --max-pages)", None, "G1")
        elif not self.sitemap_only and not self.rate_limited:
            for u in self.sitemap_urls:
                if u in self.pages and self.pages[u].get("status") == 200 and not self.inlinks.get(u) and u != normalize_url(self.start):
                    self.issue("medium", "orphan_page", "In sitemap but not linked from any crawled page", u, "G1")
        if not self.sitemap_urls and not self.rate_limited:
            self.issue("high", "no_sitemap_urls", "No sitemap URLs found (robots.txt Sitemap: or /sitemap.xml)", self.start, "G1")

    # --------------------------------------------------------------- optional
    def compare_rendered(self, limit: int = 3):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.issue("info", "render_skipped", "playwright not installed; skip rendered comparison", None, "G2")
            return
        from seo_lib import parse_page as pp
        targets = [u for u, r in self.pages.items() if r.get("word_count") is not None][:limit]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context()
            for u in targets:
                pg = ctx.new_page()
                try:
                    # "networkidle" never fires on sites with chat widgets / analytics beacons (seen on Wix):
                    # wait for load, then give client code a few seconds to render.
                    resp = pg.goto(u, wait_until="load", timeout=45000)
                    pg.wait_for_timeout(4000)
                    html = pg.content()
                    status = resp.status if resp else None
                    if status != 200 or re.search(r"challenge-platform|Just a moment|rate limited|captcha", html[:20000], re.I):
                        self.issue("info", "render_inconclusive", f"Headless browser got {status} / challenge page - rendered comparison skipped", u, "G2")
                        continue
                    rendered = pp(u, html)
                except Exception as e:  # noqa: BLE001
                    self.issue("info", "render_error", str(e)[:200], u, "G2")
                    continue
                finally:
                    pg.close()
                raw = self.pages[u]
                rw, ww = raw.get("word_count") or 0, rendered.word_count
                raw["rendered_word_count"] = ww
                if ww > 200 and rw < ww * 0.5:
                    self.issue("high", "js_dependent_content",
                               f"Raw HTML has {rw} words vs {ww} rendered - most content needs JavaScript (AI fetchers likely miss it)", u, "G2")
                if rendered.h1 and not raw.get("h1"):
                    self.issue("high", "js_only_h1", "H1 only appears after rendering", u, "G2")
                if set(rendered.schema_types()) - set(raw.get("schema_types") or []):
                    self.issue("medium", "js_only_jsonld", f"JSON-LD types only after rendering: {sorted(set(rendered.schema_types()) - set(raw.get('schema_types') or []))}", u, "G2")
                if rendered.canonical and rendered.canonical != raw.get("canonical"):
                    self.issue("high", "canonical_changes_after_render", f"raw {raw.get('canonical')} vs rendered {rendered.canonical}", u, "G3")
            browser.close()

    def psi(self, limit: int = 5, strategy: str = "mobile"):
        import requests
        key = os.environ.get("PSI_API_KEY")
        targets = [u for u, r in self.pages.items() if r.get("status") == 200 and r.get("word_count") is not None][:limit]
        for u in targets:
            params = {"url": u, "strategy": strategy, "category": "performance"}
            if key:
                params["key"] = key
            try:
                j = requests.get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed", params=params, timeout=120).json()
            except Exception as e:  # noqa: BLE001
                self.issue("info", "psi_error", str(e)[:200], u, "G7")
                continue
            if "error" in j:
                msg = j["error"].get("message", "")[:200]
                if not key and ("quota" in msg.lower() or j["error"].get("code") == 429):
                    self.issue("info", "psi_quota", "PageSpeed Insights shared quota exhausted - set PSI_API_KEY (free key from Google Cloud) and re-run", u, "G7")
                    break
                self.issue("info", "psi_error", msg, u, "G7")
                continue
            field = (j.get("loadingExperience") or {}).get("metrics") or {}
            out = {}
            for k, name, good in (("LARGEST_CONTENTFUL_PAINT_MS", "LCP_ms", 2500),
                                  ("INTERACTION_TO_NEXT_PAINT", "INP_ms", 200),
                                  ("CUMULATIVE_LAYOUT_SHIFT_SCORE", "CLS_x100", 10)):
                if k in field:
                    v = field[k]["percentile"]
                    out[name] = v
                    if v > good:
                        self.issue("medium", "cwv_" + name.split("_")[0].lower(), f"Field p75 {name}={v} (good <= {good})", u, "G7")
            if not field:
                out["field"] = "no CrUX field data (low traffic); lab only"
            lab = j.get("lighthouseResult", {}).get("audits", {})
            out["lab_LCP"] = lab.get("largest-contentful-paint", {}).get("displayValue")
            out["lab_TBT"] = lab.get("total-blocking-time", {}).get("displayValue")
            out["lab_CLS"] = lab.get("cumulative-layout-shift", {}).get("displayValue")
            self.pages[u]["psi"] = out

    # ------------------------------------------------------------------ report
    def report(self) -> dict:
        for r in self.pages.values():
            r.pop("_hreflang_final", None)
        self.issues.sort(key=lambda i: (SEV_ORDER[i["severity"]], i["code"], i["url"] or ""))
        counts = Counter(i["severity"] for i in self.issues)
        return {"start": self.start, "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "pages_crawled": len(self.pages), "sitemap_urls": len(self.sitemap_urls),
                "sitemap_files": self.sitemap_files,
                "dev_mode": {"site_url": self.site_url, "local": normalize_url("/", self.start)} if self.site_url else None,
                "robots": {"status": self.robots.status if self.robots else None,
                           "sitemaps": self.robots.sitemaps if self.robots else [],
                           "verdicts": {b: self.robots.can_fetch(b, normalize_url("/", self.start)) for b in list(BOTS) + ["Google-Extended", "Applebot-Extended"]} if self.robots else {}},
                "inconclusive": self.inconclusive or (f"{len(self.rate_limited)} requests were rate-limited (429/503); affected checks are incomplete" if self.rate_limited else None),
                "rate_limited_urls": self.rate_limited,
                "summary": dict(counts), "issues": self.issues, "pages": list(self.pages.values())}


def to_markdown(rep: dict) -> str:
    lines = [f"# Site audit: {rep['start']}", "", f"Generated {rep['generated']}. Pages crawled: {rep['pages_crawled']}. Sitemap URLs: {rep['sitemap_urls']}.", ""]
    if rep.get("dev_mode"):
        lines += [f"> **Dev mode:** production URLs ({rep['dev_mode']['site_url']}) mapped onto {rep['dev_mode']['local']}; live-only checks skipped.", ""]
    if rep.get("inconclusive"):
        lines += [f"> **INCONCLUSIVE:** {rep['inconclusive']}", ""]
    s = rep["summary"]
    lines.append("**Issues:** " + ", ".join(f"{k}: {s.get(k, 0)}" for k in SEV_ORDER) + "")
    lines += ["", "## robots.txt verdicts (home page)", "", "| Bot | Allowed |", "|---|---|"]
    for b, ok in rep["robots"]["verdicts"].items():
        lines.append(f"| {b} | {'yes' if ok else '**NO**'} |")
    # Group identical findings that repeat across pages (template-level issues) into one row.
    groups: dict = {}
    for i in rep["issues"]:
        groups.setdefault((i["severity"], i["gate"], i["code"], i["message"]), []).append(i["url"])
    lines += ["", "## Issues", "", "Identical findings on several pages are grouped - usually one template fix.", "",
              "| Severity | Gate | Code | Pages | Detail | Example URLs |", "|---|---|---|---|---|---|"]
    for (sev, gate, code, msg), urls in sorted(groups.items(), key=lambda kv: (SEV_ORDER[kv[0][0]], -len(kv[1]), kv[0][2])):
        ex = ", ".join(u for u in urls[:3] if u) + (f" (+{len(urls) - 3} more)" if len(urls) > 3 else "")
        lines.append(f"| {sev} | {gate or ''} | {code} | {len(urls)} | {msg.replace('|', '/')} | {ex} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start", help="Start URL (home page) or a sitemap URL")
    ap.add_argument("--max-pages", type=int, default=100)
    ap.add_argument("--delay", type=float, default=0.5, help="Seconds between requests (be polite)")
    ap.add_argument("--sitemap-only", action="store_true", help="Audit only sitemap URLs, don't follow links")
    ap.add_argument("--include-subdomains", action="store_true")
    ap.add_argument("--site-url", help="Dev/preview mode: production origin (e.g. https://www.example.com). Its URLs in "
                    "canonicals, links, hreflang and sitemaps are mapped onto the local server; live-only checks are skipped")
    ap.add_argument("--compare-rendered", action="store_true", help="Compare raw vs rendered DOM (playwright)")
    ap.add_argument("--psi", action="store_true", help="Fetch PageSpeed Insights for top pages")
    ap.add_argument("--out", default=None, help="Write <out>.json and <out>.md")
    ap.add_argument("--fail-on", choices=list(SEV_ORDER), default=None, help="Exit 1 if any issue at or above this severity (CI use)")
    a = ap.parse_args(argv)

    start = normalize_url(a.start)
    if not start:
        ap.error("start must be an http(s) URL")
    is_sitemap = start.endswith((".xml", ".xml.gz"))
    home = normalize_url("/", start)
    au = Audit(home if is_sitemap else start, a.max_pages, a.delay, a.sitemap_only or is_sitemap, a.include_subdomains)
    au.check_robots()
    au.check_soft_404()
    if a.site_url:
        au.site_url = normalize_url(a.site_url)
    else:
        au.check_host_variants()  # live-only: http/https and www/apex redirects
    seeds = [start] if is_sitemap else (au.robots.sitemaps if au.robots and au.robots.sitemaps else [normalize_url("/sitemap.xml", start)])
    seeds = [au.to_local(u) for u in seeds]
    au.load_sitemaps(seeds)
    au.crawl()
    au.site_checks()
    if a.compare_rendered:
        au.compare_rendered()
    if a.psi:
        au.psi()
    rep = au.report()
    md = to_markdown(rep)
    if a.out:
        Path(a.out + ".json").write_text(json.dumps(rep, indent=2, default=list))
        Path(a.out + ".md").write_text(md)
        print(f"Wrote {a.out}.json and {a.out}.md")
    else:
        print(md)
    if a.fail_on:
        threshold = SEV_ORDER[a.fail_on]
        if any(SEV_ORDER[i["severity"]] <= threshold for i in rep["issues"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
