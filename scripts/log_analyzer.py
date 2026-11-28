#!/usr/bin/env python3
"""Analyse web server / CDN logs for search & AI bot activity and AI referrals.

Reads Apache/Nginx "combined" logs, plain or .gz, and JSON-lines logs
(e.g. Cloudflare Logpush: ClientRequestUserAgent, EdgeResponseStatus,
ClientRequestURI, ClientIP, ClientRequestReferer; or generic keys
user_agent/status/path/ip/referer).

Reports per bot: hits, status-code mix, top paths, error/blocked share,
last seen; spoofed Googlebot/bingbot (with --verify-dns: reverse + forward
DNS); human visits arriving from AI assistants (referrer-based).

Usage:
  python scripts/log_analyzer.py access.log access.log.1.gz --top 15
  python scripts/log_analyzer.py cf-logs.jsonl --json out.json --verify-dns
  python scripts/log_analyzer.py access.log --paths priority-urls.txt   # which priority pages bots never fetched
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import socket
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

# token (case-insensitive substring of UA) -> (vendor, role). Order matters: specific first.
BOT_PATTERNS: list[tuple[str, str, str]] = [
    ("Google-Extended", "Google", "token-only"),
    ("Google-Agent", "Google", "agent"),
    ("Googlebot-Image", "Google", "search"), ("Googlebot-Video", "Google", "search"), ("Googlebot-News", "Google", "search"),
    ("Storebot-Google", "Google", "search"), ("Google-InspectionTool", "Google", "tool"), ("GoogleOther", "Google", "other"),
    ("AdsBot-Google", "Google", "ads"), ("Googlebot", "Google", "search"),
    ("bingbot", "Microsoft", "search"), ("BingPreview", "Microsoft", "search"), ("adidxbot", "Microsoft", "ads"),
    ("OAI-SearchBot", "OpenAI", "search"), ("ChatGPT-User", "OpenAI", "user-fetch"), ("ChatGPT Agent", "OpenAI", "agent"), ("GPTBot", "OpenAI", "training"),
    ("Claude-SearchBot", "Anthropic", "search"), ("Claude-User", "Anthropic", "user-fetch"), ("ClaudeBot", "Anthropic", "training"), ("anthropic-ai", "Anthropic", "training"),
    ("PerplexityBot", "Perplexity", "search"), ("Perplexity-User", "Perplexity", "user-fetch"),
    ("Applebot-Extended", "Apple", "token-only"), ("Applebot", "Apple", "search"),
    ("meta-externalagent", "Meta", "training"), ("meta-externalfetcher", "Meta", "user-fetch"), ("meta-webindexer", "Meta", "search"), ("facebookexternalhit", "Meta", "preview"),
    ("Amazonbot", "Amazon", "training"), ("CCBot", "Common Crawl", "training"), ("Bytespider", "ByteDance", "training"),
    ("DuckDuckBot", "DuckDuckGo", "search"), ("DuckAssistBot", "DuckDuckGo", "user-fetch"), ("YandexBot", "Yandex", "search"),
    ("Baiduspider", "Baidu", "search"), ("cohere-ai", "Cohere", "training"), ("MistralAI-User", "Mistral", "user-fetch"),
    ("YouBot", "You.com", "search"), ("Diffbot", "Diffbot", "training"), ("AhrefsBot", "Ahrefs", "seo-tool"), ("SemrushBot", "Semrush", "seo-tool"),
]
AI_REFERRERS = re.compile(r"(^|\.)(chatgpt\.com|chat\.openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|bard\.google\.com|"
                          r"copilot\.microsoft\.com|edgeservices\.bing\.com|meta\.ai|deepseek\.com|grok\.com|you\.com|phind\.com|"
                          r"chat\.mistral\.ai|poe\.com)$", re.I)
VERIFY_DOMAINS = {"Googlebot": (".googlebot.com", ".google.com", ".googleusercontent.com"),
                  "bingbot": (".search.msn.com",)}
COMBINED = re.compile(r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) \S+'
                      r'(?: "(?P<ref>[^"]*)" "(?P<ua>[^"]*)")?')


def classify(ua: str) -> tuple[str, str, str] | None:
    low = ua.lower()
    for tok, vendor, role in BOT_PATTERNS:
        if tok.lower() in low:
            return tok, vendor, role
    return None


def open_any(path: str):
    return gzip.open(path, "rt", errors="replace") if path.endswith(".gz") else open(path, errors="replace")


def records(paths: list[str]):
    for p in paths:
        with open_any(p) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                if line.startswith("{"):
                    try:
                        j = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    yield {"ip": j.get("ClientIP") or j.get("ip") or j.get("remote_addr", ""),
                           "path": j.get("ClientRequestURI") or j.get("path") or j.get("request_uri") or j.get("url", ""),
                           "status": int(j.get("EdgeResponseStatus") or j.get("status") or 0),
                           "ua": j.get("ClientRequestUserAgent") or j.get("user_agent") or j.get("http_user_agent", ""),
                           "ref": j.get("ClientRequestReferer") or j.get("referer") or j.get("http_referer", ""),
                           "time": str(j.get("EdgeStartTimestamp") or j.get("time") or j.get("timestamp", ""))}
                    continue
                m = COMBINED.match(line)
                if m:
                    d = m.groupdict()
                    yield {"ip": d["ip"], "path": d["path"], "status": int(d["status"]), "ua": d["ua"] or "",
                           "ref": d["ref"] or "", "time": d["time"]}


_dns_cache: dict[tuple[str, str], bool] = {}


def verify_ip(ip: str, bot: str) -> bool:
    key = (ip, bot)
    if key in _dns_cache:
        return _dns_cache[key]
    ok = False
    try:
        host = socket.gethostbyaddr(ip)[0].lower()
        if host.endswith(VERIFY_DOMAINS[bot]):
            ok = ip in socket.gethostbyname_ex(host)[2]
    except (OSError, socket.herror, socket.gaierror):
        ok = False
    _dns_cache[key] = ok
    return ok


def analyse(paths: list[str], verify_dns: bool = False, top: int = 10, priority: list[str] | None = None) -> dict:
    bots: dict[str, dict] = {}
    path_hits: dict[str, Counter] = defaultdict(Counter)
    ai_refs, ai_ref_pages = Counter(), Counter()
    total = 0
    spoof = Counter()
    for r in records(paths):
        total += 1
        c = classify(r["ua"])
        if not c:
            host = (urlparse(r["ref"]).hostname or "") if r["ref"] and r["ref"] != "-" else ""
            if host and AI_REFERRERS.search(host):
                ai_refs[host] += 1
                ai_ref_pages[r["path"].split("?")[0]] += 1
            continue
        tok, vendor, role = c
        if verify_dns and tok in VERIFY_DOMAINS and not verify_ip(r["ip"], tok):
            spoof[tok] += 1
            continue
        b = bots.setdefault(tok, {"vendor": vendor, "role": role, "hits": 0, "status": Counter(), "last_seen": ""})
        b["hits"] += 1
        b["status"][str(r["status"])] += 1
        b["last_seen"] = r["time"] or b["last_seen"]
        path_hits[tok][r["path"].split("?")[0]] += 1
    out_bots = {}
    for tok, b in sorted(bots.items(), key=lambda kv: -kv[1]["hits"]):
        errors = sum(v for k, v in b["status"].items() if k[0] in "45")
        out_bots[tok] = {"vendor": b["vendor"], "role": b["role"], "hits": b["hits"], "status": dict(b["status"]),
                         "error_share": round(errors / b["hits"], 3), "last_seen": b["last_seen"],
                         "top_paths": path_hits[tok].most_common(top)}
    findings = []
    for tok, b in out_bots.items():
        if b["role"] in ("search", "user-fetch") and b["error_share"] > 0.2 and b["hits"] >= 10:
            blocked = {k: v for k, v in b["status"].items() if k in ("401", "403", "429", "503")}
            findings.append(f"{tok}: {b['error_share']:.0%} of {b['hits']} hits are 4xx/5xx {blocked} - check WAF/rate limits (gate G2)")
    for tok, n in spoof.items():
        findings.append(f"{n} hits claimed to be {tok} but failed reverse/forward DNS - spoofed (excluded above)")
    for tok in ("OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "bingbot", "Googlebot"):
        if tok not in out_bots:
            findings.append(f"No {tok} hits in these logs - if you want visibility there, check robots.txt/WAF and discovery")
    never = []
    if priority:
        seen_any = set().union(*[set(c) for t, c in path_hits.items() if bots[t]["role"] == "search"]) if path_hits else set()
        never = [p for p in priority if urlparse(p).path not in seen_any and p not in seen_any]
        if never:
            findings.append(f"{len(never)} priority paths were never fetched by any search bot")
    return {"lines": total, "bots": out_bots, "spoofed": dict(spoof), "ai_referrals": dict(ai_refs.most_common()),
            "ai_referral_landing_pages": ai_ref_pages.most_common(top), "priority_never_crawled": never, "findings": findings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--verify-dns", action="store_true", help="Reverse+forward DNS check for Googlebot/bingbot (slow)")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--paths", help="File of priority paths/URLs to check for bot coverage")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    prio = [l.strip() for l in Path(a.paths).read_text().splitlines() if l.strip()] if a.paths else None
    rep = analyse(a.logs, a.verify_dns, a.top, prio)
    print(f"Parsed {rep['lines']} log lines\n")
    print(f"{'bot':<22}{'vendor':<13}{'role':<12}{'hits':>8}{'err%':>7}  status")
    for tok, b in rep["bots"].items():
        print(f"{tok:<22}{b['vendor']:<13}{b['role']:<12}{b['hits']:>8}{b['error_share']*100:>6.0f}%  {b['status']}")
    if rep["ai_referrals"]:
        print("\nHuman visits from AI assistants (referrer):", rep["ai_referrals"])
        print("Top landing pages:", rep["ai_referral_landing_pages"])
    print("\nFindings:")
    for f in rep["findings"] or ["none"]:
        print(" -", f)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
