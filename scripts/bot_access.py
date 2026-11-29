#!/usr/bin/env python3
"""Check how your site responds to AI and search bots.

For each URL: fetch as a normal browser (baseline), then as each bot user
agent. Report status, final URL, bytes, word count, whether H1 / canonical /
JSON-LD survive, signs of a challenge page (Cloudflare/Akamai/captcha), and
the robots.txt verdict for each bot token (including token-only controls
Google-Extended and Applebot-Extended).

Limitations (also printed): UA spoofing shows how your server/CDN treats that
UA *string*. WAFs that verify bots by IP may treat the real crawler
differently (allow verified bots, or block unverified spoofers). Confirm with
server/CDN logs (scripts/log_analyzer.py).

Usage:
  python scripts/bot_access.py https://www.example.com/ https://www.example.com/products/x
  python scripts/bot_access.py --urls urls.txt --bots search --json out.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo_lib import BOTS, BROWSER_UA, TOKEN_ONLY, RobotsTxt, fetch, parse_page  # noqa: E402

CHALLENGE_MARKERS = [
    r"cf-chl|challenge-platform|Just a moment\.\.\.|Attention Required! \| Cloudflare",
    r"captcha|g-recaptcha|hcaptcha|turnstile",
    r"Access Denied|Request unsuccessful\. Incapsula|_Incapsula_Resource|akamai|Reference #\d+\.",
    r"Pardon Our Interruption|px-captcha|perimeterx|datadome",
]


def looks_challenged(status, text: str, headers: dict) -> str | None:
    if status in (403, 429, 503) and (headers.get("server", "").lower().startswith("cloudflare") or "cf-ray" in headers):
        return f"Cloudflare {status}"
    for pat in CHALLENGE_MARKERS:
        if re.search(pat, text[:20000], re.I):
            return "challenge/captcha markers in body"
    return None


def summarize(f):
    rec = {"status": f.status, "final_url": f.final_url, "bytes": len(f.body), "ms": f.elapsed_ms, "error": f.error}
    if f.status and "html" in f.content_type:
        p = parse_page(f.final_url, f.text, f.headers)
        rec.update({"words": p.word_count, "h1": bool(p.h1), "canonical": p.canonical, "jsonld": len(p.jsonld),
                    "noindex": p.noindex, "title": p.title})
    rec["challenge"] = looks_challenged(f.status, f.text if f.body else "", f.headers)
    return rec


def check_url(url: str, bots: list[str], robots: RobotsTxt, pause: float = 1.0) -> dict:
    base = summarize(fetch(url, BROWSER_UA))
    out = {"url": url, "browser": base, "bots": {}}
    if base["status"] is None or base["status"] in (429, 503) or base.get("challenge"):
        out["inconclusive"] = (f"browser baseline got {base['status'] or base.get('error')}"
                               f"{' (' + base['challenge'] + ')' if base.get('challenge') else ''}: this network is rate-limited or "
                               "challenged, so per-bot results can't be compared. Re-run later / slower / from another network.")
        robots_known = not (robots.status is None or robots.status in (429, 503))
        for b in bots:
            allowed = robots.can_fetch(b, url) if robots_known else None
            out["bots"][b] = {"robots_allowed": allowed, "robots_group": robots.group_for(b),
                              "role": BOTS[b]["role"], "status": None, "problems": ["disallowed by robots.txt"] if allowed is False else []}
        out["token_only"] = {t: robots.can_fetch(t, url) for t in TOKEN_ONLY}
        return out
    for b in bots:
        time.sleep(pause)
        r = summarize(fetch(url, BOTS[b]["ua"]))
        r["robots_allowed"] = robots.can_fetch(b, url)
        r["robots_group"] = robots.group_for(b)
        problems = []
        if not r["robots_allowed"]:
            problems.append("disallowed by robots.txt")
        if r["status"] != base["status"]:
            problems.append(f"status {r['status']} vs browser {base['status']}")
        if r.get("challenge"):
            problems.append(r["challenge"])
        if base.get("words") and (r.get("words") or 0) < base["words"] * 0.6:
            problems.append(f"content shrinks ({r.get('words')} vs {base['words']} words)")
        if base.get("h1") and not r.get("h1"):
            problems.append("H1 missing")
        if base.get("jsonld") and not r.get("jsonld"):
            problems.append("JSON-LD missing")
        if r.get("final_url") != base.get("final_url"):
            problems.append(f"redirected to {r.get('final_url')}")
        if r["status"] in (401, 403, 429, 503) or r.get("challenge"):
            # Spoofed UA from a non-vendor IP: WAFs that verify bots by IP block it even when the real bot is allowed.
            problems.append("UA blocked - real block OR WAF spoof protection; verify real-bot hits in server/CDN logs "
                            "(log_analyzer.py) or the vendor's URL Inspection before changing anything")
        r["problems"] = problems
        r["role"] = BOTS[b]["role"]
        out["bots"][b] = r
    out["token_only"] = {t: robots.can_fetch(t, url) for t in TOKEN_ONLY}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--urls", dest="url_file", help="File with one URL per line")
    ap.add_argument("--bots", default="all", help="all | search | comma list of tokens")
    ap.add_argument("--json", help="Write JSON results here")
    ap.add_argument("--pause", type=float, default=1.0, help="Seconds between requests (avoid tripping rate limits)")
    a = ap.parse_args(argv)
    urls = list(a.urls)
    if a.url_file:
        urls += [l.strip() for l in Path(a.url_file).read_text().splitlines() if l.strip() and not l.startswith("#")]
    if not urls:
        ap.error("give at least one URL")
    if a.bots == "all":
        bots = list(BOTS)
    elif a.bots == "search":
        bots = [k for k, v in BOTS.items() if v["role"] in ("search", "user-fetch")]
    else:
        bots = [b.strip() for b in a.bots.split(",")]
        unknown = [b for b in bots if b not in BOTS]
        if unknown:
            ap.error(f"unknown bots {unknown}; known: {list(BOTS)}")

    robots_cache: dict[str, RobotsTxt] = {}
    results, any_problem = [], False
    for u in urls:
        host = re.match(r"https?://[^/]+", u).group(0)
        robots = robots_cache.setdefault(host, RobotsTxt.fetch_for(u))
        res = check_url(u, bots, robots, a.pause)
        results.append(res)
        b = res["browser"]
        print(f"\n{u}\n  browser: {b['status']} {b.get('words', '-')} words, h1={b.get('h1')}, jsonld={b.get('jsonld')}, canonical={b.get('canonical')}")
        if res.get("inconclusive"):
            print(f"  !! INCONCLUSIVE: {res['inconclusive']}")
            if robots.status is None or robots.status in (429, 503):
                print(f"  robots.txt also unavailable to this network ({robots.status}); verdicts unknown")
            else:
                print("  robots.txt only: " + ", ".join(f"{n}={'allow' if r['robots_allowed'] else 'BLOCK'}" for n, r in res["bots"].items()))
            continue
        print(f"  {'bot':<20}{'role':<11}{'robots':<8}{'status':<8}{'words':<7}problems")
        for name, r in res["bots"].items():
            flag = "OK" if not r["problems"] else "; ".join(r["problems"])
            if r["problems"] and r["role"] in ("search", "user-fetch"):
                any_problem = True
            print(f"  {name:<20}{r['role']:<11}{'allow' if r['robots_allowed'] else 'BLOCK':<8}{str(r['status']):<8}{str(r.get('words', '-')):<7}{flag}")
        print("  token-only: " + ", ".join(f"{t}={'allow' if v else 'BLOCK'}" for t, v in res["token_only"].items()))
    print("\nNote: UA spoofing tests your server/CDN response to the UA string only. Verify real bot access in logs.")
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=2))
        print(f"Wrote {a.json}")
    return 1 if any_problem else 0


if __name__ == "__main__":
    sys.exit(main())
