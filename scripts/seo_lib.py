"""Shared helpers for the chatbot-seo tools.

Standard library + requests + beautifulsoup4 + lxml. Nothing here installs
packages or sends data anywhere except the URLs you pass in.
"""
from __future__ import annotations

import gzip
import json
import re
import time
from dataclasses import dataclass, field
from typing import Iterable
from urllib.parse import urljoin, urlparse, urlunparse, unquote

import requests
from bs4 import BeautifulSoup

__all__ = [
    "BOTS", "BROWSER_UA", "Fetched", "fetch", "normalize_url", "same_site",
    "RobotsTxt", "PageData", "parse_page", "parse_sitemap", "visible_text",
]

# ---------------------------------------------------------------------------
# User agents. Tokens are what robots.txt groups match; UA strings are what is
# sent. Strings follow each vendor's published format (verified 2026-11-29).
# Spoofing a UA cannot prove the vendor's real IPs pass your WAF; it only
# shows how your server/CDN responds to that UA string.
# ---------------------------------------------------------------------------
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

BOTS: dict[str, dict] = {
    "Googlebot": {"vendor": "Google", "role": "search",
                  "ua": "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"},
    "bingbot": {"vendor": "Microsoft", "role": "search",
                "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/131.0.0.0 Safari/537.36"},
    "OAI-SearchBot": {"vendor": "OpenAI", "role": "search",
                      "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.3; +https://openai.com/searchbot"},
    "ChatGPT-User": {"vendor": "OpenAI", "role": "user-fetch",
                     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot"},
    "GPTBot": {"vendor": "OpenAI", "role": "training",
               "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot"},
    "Claude-SearchBot": {"vendor": "Anthropic", "role": "search",
                         "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)"},
    "Claude-User": {"vendor": "Anthropic", "role": "user-fetch",
                    "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)"},
    "ClaudeBot": {"vendor": "Anthropic", "role": "training",
                  "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)"},
    "PerplexityBot": {"vendor": "Perplexity", "role": "search",
                      "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)"},
    "Perplexity-User": {"vendor": "Perplexity", "role": "user-fetch",
                        "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)"},
    "Applebot": {"vendor": "Apple", "role": "search",
                 "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)"},
    "meta-externalagent": {"vendor": "Meta", "role": "training",
                           "ua": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)"},
    "Amazonbot": {"vendor": "Amazon", "role": "training",
                  "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot) Chrome/119.0.6045.214 Safari/537.36"},
    "CCBot": {"vendor": "Common Crawl", "role": "training",
              "ua": "CCBot/2.0 (https://commoncrawl.org/faq/)"},
}
# Tokens that exist only in robots.txt (no crawler of their own).
TOKEN_ONLY = {"Google-Extended": "Google", "Applebot-Extended": "Apple"}

SEARCH_BOTS = [k for k, v in BOTS.items() if v["role"] in ("search", "user-fetch")]

# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------
@dataclass
class Fetched:
    url: str
    final_url: str
    status: int | None
    headers: dict
    body: bytes
    redirects: list[tuple[int, str]]
    elapsed_ms: int
    error: str | None = None

    @property
    def text(self) -> str:
        enc = None
        ctype = self.headers.get("content-type", "")
        m = re.search(r"charset=([\w-]+)", ctype, re.I)
        if m:
            enc = m.group(1)
        try:
            return self.body.decode(enc or "utf-8", errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").split(";")[0].strip().lower()


_session = requests.Session()


RETRY_STATUSES = (429, 503)
MAX_RETRY_WAIT = 30.0
RATE_LIMIT = {"hits": 0}  # count of 429/503 responses seen this process (tools use it to back off / mark inconclusive)


def _retry_after(headers: dict, attempt: int) -> float:
    v = headers.get("retry-after", "")
    try:
        return min(float(v), MAX_RETRY_WAIT)
    except ValueError:
        return min(2.0 * (2 ** attempt), MAX_RETRY_WAIT)


def fetch(url: str, ua: str = BROWSER_UA, timeout: float = 20.0,
          max_bytes: int = 10_000_000, allow_redirects: bool = True, retries: int = 2) -> Fetched:
    """GET a URL, recording the redirect chain. Never raises for HTTP errors.

    On 429/503 it honours Retry-After (capped at 30 s) or backs off
    exponentially, up to `retries` extra attempts. A final 429/503 is returned
    as-is; callers should treat it as "rate limited / inconclusive", not as a
    property of the page.
    """
    t0 = time.monotonic()
    for attempt in range(retries + 1):
        try:
            r = _session.get(url, headers={"User-Agent": ua, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                                           "Accept-Language": "en"},
                             timeout=timeout, allow_redirects=allow_redirects, stream=True)
            body = b""
            for chunk in r.iter_content(65536):
                body += chunk
                if len(body) >= max_bytes:
                    break
            r.close()
            headers = {k.lower(): v for k, v in r.headers.items()}
            if r.status_code in RETRY_STATUSES:
                RATE_LIMIT["hits"] += 1
                if attempt < retries:
                    time.sleep(_retry_after(headers, attempt))
                    continue
            chain = [(h.status_code, h.headers.get("location", "")) for h in r.history]
            return Fetched(url, r.url, r.status_code, headers, body, chain, int((time.monotonic() - t0) * 1000))
        except requests.RequestException as e:
            if attempt < retries:
                time.sleep(1.0 + attempt)
                continue
            return Fetched(url, url, None, {}, b"", [], int((time.monotonic() - t0) * 1000), error=type(e).__name__ + ": " + str(e)[:200])
    raise AssertionError("unreachable")


def normalize_url(url: str, base: str | None = None) -> str | None:
    """Absolute URL without fragment; lowercase scheme/host; default ports removed."""
    if base:
        url = urljoin(base, url)
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.netloc:
        return None
    host = p.hostname.lower() if p.hostname else ""
    port = p.port
    netloc = host if port in (None, 80 if p.scheme == "http" else 443) else f"{host}:{port}"
    path = p.path or "/"
    return urlunparse((p.scheme.lower(), netloc, path, "", p.query, ""))


def same_site(a: str, b: str) -> bool:
    ha, hb = urlparse(a).hostname or "", urlparse(b).hostname or ""
    strip = lambda h: h[4:] if h.startswith("www.") else h
    return strip(ha) == strip(hb)

# ---------------------------------------------------------------------------
# robots.txt (RFC 9309 + Google's documented matching behaviour)
# ---------------------------------------------------------------------------
class RobotsTxt:
    """Parse robots.txt and answer can_fetch(token, url) the way Google does:
    - the most specific matching user-agent group wins (one group only);
      multiple groups naming the same agent are merged;
    - within a group, the longest matching path rule wins; Allow wins ties;
    - '*' wildcard and '$' end anchor are supported; matching is case-sensitive
      on the path; user-agent matching is case-insensitive.
    """

    def __init__(self, text: str = "", status: int | None = 200):
        self.status = status
        self.groups: list[tuple[list[str], list[tuple[str, str]]]] = []
        self.sitemaps: list[str] = []
        self.content_signals: list[str] = []
        self.crawl_delays: dict[str, str] = {}
        self._parse(text or "")

    def _parse(self, text: str) -> None:
        agents: list[str] = []
        rules: list[tuple[str, str]] = []
        last_was_agent = False
        for raw in text.lstrip("﻿").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, val = line.split(":", 1)
            key, val = key.strip().lower(), val.strip()
            if key == "user-agent":
                if not last_was_agent and (agents or rules):
                    self.groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(val.lower())
                last_was_agent = True
                continue
            last_was_agent = False
            if key in ("allow", "disallow"):
                if agents:
                    rules.append((key, val))
            elif key == "sitemap":
                self.sitemaps.append(val)
            elif key == "content-signal":
                self.content_signals.append(val)
            elif key == "crawl-delay":
                for a in agents:
                    self.crawl_delays[a] = val
        if agents:
            self.groups.append((agents, rules))

    def _rules_for(self, token: str) -> list[tuple[str, str]] | None:
        token = token.lower()
        exact = [r for a, r in self.groups if token in a]
        if exact:
            return [x for r in exact for x in r]
        star = [r for a, r in self.groups if "*" in a]
        if star:
            return [x for r in star for x in r]
        return None

    def group_for(self, token: str) -> str:
        token = token.lower()
        if any(token in a for a, _ in self.groups):
            return token
        if any("*" in a for a, _ in self.groups):
            return "*"
        return "(none)"

    @staticmethod
    def _match(pattern: str, path: str) -> bool:
        if pattern == "":
            return False
        anchored = pattern.endswith("$")
        if anchored:
            pattern = pattern[:-1]
        regex = "".join(".*" if c == "*" else re.escape(c) for c in pattern)
        regex = "^" + regex + ("$" if anchored else "")
        return re.match(regex, path) is not None

    def can_fetch(self, token: str, url: str) -> bool:
        # 4xx (except 429): no restrictions. 429/5xx/unreachable: treat as full disallow
        # (Google's documented behaviour: 429 is handled like a server error).
        if self.status is None or self.status >= 500 or self.status == 429:
            return False
        if 400 <= self.status < 500:
            return True
        rules = self._rules_for(token)
        if not rules:
            return True
        p = urlparse(url)
        path = unquote(p.path or "/") + (("?" + p.query) if p.query else "")
        best_len, verdict = -1, True
        for kind, pat in rules:
            if self._match(unquote(pat), path):
                plen = len(pat)
                if plen > best_len or (plen == best_len and kind == "allow"):
                    best_len, verdict = plen, (kind == "allow")
        return verdict

    @classmethod
    def fetch_for(cls, site_url: str, ua: str = BROWSER_UA) -> "RobotsTxt":
        p = urlparse(site_url)
        f = fetch(f"{p.scheme}://{p.netloc}/robots.txt", ua=ua, timeout=15)
        rt = cls(f.text if f.status and f.status < 400 else "", f.status)
        rt.fetched = f  # type: ignore[attr-defined]
        return rt

# ---------------------------------------------------------------------------
# HTML extraction
# ---------------------------------------------------------------------------
@dataclass
class PageData:
    url: str
    title: str | None = None
    meta_description: str | None = None
    canonical: str | None = None
    canonicals: list[str] = field(default_factory=list)
    meta_robots: str = ""
    x_robots: str = ""
    lang: str | None = None
    viewport: bool = False
    h1: list[str] = field(default_factory=list)
    headings: list[tuple[int, str]] = field(default_factory=list)
    hreflang: dict[str, str] = field(default_factory=dict)
    og: dict[str, str] = field(default_factory=dict)
    jsonld: list = field(default_factory=list)
    jsonld_errors: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    nofollow_links: int = 0
    images: int = 0
    images_missing_alt: int = 0
    word_count: int = 0
    main_word_count: int = 0
    bot_robots: dict[str, str] = field(default_factory=dict)  # per-bot meta/X-Robots-Tag directives
    microdata_types: list[str] = field(default_factory=list)
    text: str = ""
    meta_refresh: str | None = None

    @staticmethod
    def _has(directives: str, *names: str) -> bool:
        toks = [t.strip() for t in directives.split(",")]
        return any(t in names for t in toks)

    @property
    def noindex(self) -> bool:
        """noindex for all crawlers (generic robots meta / unscoped X-Robots-Tag)."""
        return self._has(self.meta_robots + "," + self.x_robots, "noindex", "none")

    def noindex_for(self, bot: str) -> bool:
        return self.noindex or self._has(self.bot_robots.get(bot.lower(), ""), "noindex", "none")

    @property
    def nosnippet(self) -> bool:
        return self._has(self.meta_robots + "," + self.x_robots, "nosnippet")

    def schema_types(self) -> list[str]:
        out: list[str] = []
        for node in iter_jsonld_nodes(self.jsonld):
            t = node.get("@type")
            out.extend(t if isinstance(t, list) else [t] if t else [])
        return out


def iter_jsonld_nodes(data) -> Iterable[dict]:
    """Yield every dict node with an @type, descending into @graph and nested values."""
    stack = list(data) if isinstance(data, list) else [data]
    while stack:
        n = stack.pop()
        if isinstance(n, dict):
            if "@type" in n:
                yield n
            for k, v in n.items():
                if isinstance(v, (dict, list)):
                    stack.extend(v if isinstance(v, list) else [v])
        elif isinstance(n, list):
            stack.extend(n)


def visible_text(soup: BeautifulSoup) -> str:
    s = BeautifulSoup(str(soup), "lxml")
    for t in s(["script", "style", "noscript", "template", "svg"]):
        t.decompose()
    return re.sub(r"\s+", " ", s.get_text(" ")).strip()


_BOT_NAMES = {b.lower() for b in BOTS} | {"googlebot-news", "googlebot-image", "msnbot"}
_COLON_DIRECTIVES = {"max-snippet", "max-image-preview", "max-video-preview", "unavailable_after"}


def _split_x_robots(value: str, per_bot: dict) -> str:
    """X-Robots-Tag may scope directives to a bot ("bingbot: noindex"). Return the unscoped part; put
    scoped parts in per_bot. Colon directives like max-snippet:20 / unavailable_after: date are not bots."""
    generic, current = [], None
    for part in value.split(","):
        part = part.strip()
        m = re.match(r"^([a-z][\w-]*)\s*:\s*(.*)$", part)
        if m and m.group(1) not in _COLON_DIRECTIVES:
            current, part = m.group(1), m.group(2).strip()
        if not part:
            continue
        if current:
            per_bot[current] = per_bot.get(current, "") + "," + part.replace(" ", "")
        else:
            generic.append(part.replace(" ", ""))
    return ",".join(generic)


def parse_page(url: str, html: str, headers: dict | None = None) -> PageData:
    soup = BeautifulSoup(html, "lxml")
    d = PageData(url=url)
    headers = headers or {}
    d.x_robots = _split_x_robots(headers.get("x-robots-tag", "").lower(), d.bot_robots)
    if soup.title and soup.title.string is not None:
        d.title = re.sub(r"\s+", " ", soup.title.get_text()).strip()
    html_tag = soup.find("html")
    d.lang = html_tag.get("lang") if html_tag else None
    for m in soup.find_all("meta"):
        name = (m.get("name") or "").lower()
        prop = (m.get("property") or "").lower()
        content = m.get("content") or ""
        if name == "description":
            d.meta_description = content.strip()
        elif name == "robots":
            d.meta_robots += ("," if d.meta_robots else "") + content.lower().replace(" ", "")
        elif name.endswith("bot") or name in _BOT_NAMES:
            d.bot_robots[name] = d.bot_robots.get(name, "") + "," + content.lower().replace(" ", "")
        elif name == "viewport":
            d.viewport = True
        elif prop.startswith("og:"):
            d.og[prop] = content
        elif (m.get("http-equiv") or "").lower() == "refresh":
            d.meta_refresh = content
    for link in soup.find_all("link", href=True):
        rel = [r.lower() for r in (link.get("rel") or [])]
        if "canonical" in rel:
            c = normalize_url(link["href"], url)
            if c:
                d.canonicals.append(c)
        if "alternate" in rel and link.get("hreflang"):
            h = normalize_url(link["href"], url)
            if h:
                d.hreflang[link["hreflang"].lower()] = h
    d.canonical = d.canonicals[0] if d.canonicals else None
    for lvl in range(1, 7):
        for h in soup.find_all(f"h{lvl}"):
            txt = re.sub(r"\s+", " ", h.get_text(" ")).strip()
            d.headings.append((lvl, txt))
            if lvl == 1:
                d.h1.append(txt)
    for s in soup.find_all("script", type=re.compile(r"application/ld\+json", re.I)):
        raw = s.string or s.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            d.jsonld.append(json.loads(raw))
        except json.JSONDecodeError as e:
            d.jsonld_errors.append(f"Invalid JSON-LD: {e.msg} at line {e.lineno}")
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        n = normalize_url(href, url)
        if n:
            d.links.append(n)
            if "nofollow" in [r.lower() for r in (a.get("rel") or [])]:
                d.nofollow_links += 1
    imgs = soup.find_all("img")
    d.images = len(imgs)
    d.images_missing_alt = sum(1 for i in imgs if i.get("alt") is None)
    for el in soup.find_all(attrs={"itemtype": True}):
        d.microdata_types += [t.rstrip("/").rsplit("/", 1)[-1] for t in el["itemtype"].split()]
    for el in soup.find_all(attrs={"typeof": True}):
        d.microdata_types += [t.split(":")[-1] for t in el["typeof"].split()]
    d.text = visible_text(soup)
    d.word_count = len(d.text.split())
    # Main content: <main>/<article>/[role=main] if present, else the page minus nav/header/footer/aside chrome.
    main = soup.find("main") or soup.find(attrs={"role": "main"}) or soup.find("article")
    if main is None:
        main = BeautifulSoup(str(soup.body or soup), "lxml")
        for t in main(["nav", "header", "footer", "aside"]):
            t.decompose()
    d.main_word_count = len(visible_text(main).split())
    return d

# ---------------------------------------------------------------------------
# Sitemaps
# ---------------------------------------------------------------------------
def parse_sitemap(body: bytes) -> tuple[str, list[dict]]:
    """Return (kind, entries). kind is 'urlset', 'sitemapindex' or 'invalid'.
    Each entry: {'loc':..., 'lastmod':..., 'alternates': {hreflang: url}}"""
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    try:
        soup = BeautifulSoup(body, "lxml-xml")
    except Exception:
        return "invalid", []
    root = soup.find(["urlset", "sitemapindex"])
    if root is None:
        return "invalid", []
    kind = root.name
    entries = []
    for node in root.find_all("sitemap" if kind == "sitemapindex" else "url", recursive=False):
        loc = node.find("loc")
        if not loc or not loc.text.strip():
            continue
        e = {"loc": loc.text.strip()}
        lm = node.find("lastmod")
        if lm:
            e["lastmod"] = lm.text.strip()
        alts = {}
        for l in node.find_all("link"):
            if l.get("rel") == "alternate" and l.get("hreflang"):
                alts[l["hreflang"].lower()] = l.get("href")
        if alts:
            e["alternates"] = alts
        entries.append(e)
    return kind, entries


def iso_date_ok(s: str) -> bool:
    return re.fullmatch(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?", s) is not None


HREFLANG_RE = re.compile(r"^(x-default|[a-z]{2,3}(-[a-z]{4})?(-([a-z]{2}|\d{3}))?)$", re.I)
