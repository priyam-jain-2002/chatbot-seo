# Search engines, submission and fast indexing

AI assistants don't crawl the whole web on their own. They ground answers on search indexes: their own (OAI-SearchBot, Claude-SearchBot, PerplexityBot) and licensed ones (Bing, plus other third-party indexes). **Being properly indexed in both Google and Bing is the single biggest lever for AI visibility.**

Verified 2026-11-29.

## 1. Setup checklist (do once per site)

| Platform | Action | Why |
|---|---|---|
| Google Search Console | Verify a **Domain property** (DNS TXT record), submit the sitemap, check Page indexing and Core Web Vitals | Index coverage, URL Inspection, performance data (AI Overviews and AI Mode traffic is counted under "Web"), the generative-AI performance report and the AI-features toggle where available |
| Bing Webmaster Tools | Verify (you can import from Search Console), submit the sitemap, enable IndexNow | Bing index feeds Copilot, DuckDuckGo, Ecosia and Yahoo, and grounds several partner assistants. The **AI Performance** report shows Copilot/Bing AI citations, grounding queries and cited pages. |
| IndexNow | Host a key file and ping on publish, update or delete (below) | Near-instant discovery on Bing, Yandex, Naver, Seznam, Yep and Amazon. **Google does not participate.** |
| Google Business Profile / Bing Places / Apple Business Connect | Claim and complete them (see `offsite-entity.md`) | Local and entity answers |
| Google Merchant Center | Product feed or automatic site crawl. Configure shipping and returns. | Free listings, Shopping, and products in AI Mode |
| Yandex Webmaster / Naver Search Advisor / Baidu | Only if you target those markets | Regional engines |

Record ownership, who has access and the verification method in the project's `BUSINESS.md`.

## 2. IndexNow

Protocol (https://www.indexnow.org/documentation):

1. Generate a key: 8–128 characters, `[a-zA-Z0-9-]`. For example `openssl rand -hex 16`.
2. Host it at `https://www.example.com/<key>.txt`. The file contains just the key, UTF-8, and must return **200 directly** with no redirect.
3. Submit:
   - Single URL: `GET https://api.indexnow.org/indexnow?url=<url>&key=<key>`
   - Batch (up to **10,000 URLs** per POST):

```http
POST /indexnow HTTP/1.1
Host: api.indexnow.org
Content-Type: application/json; charset=utf-8

{"host":"www.example.com","key":"<key>","keyLocation":"https://www.example.com/<key>.txt",
 "urlList":["https://www.example.com/a","https://www.example.com/b"]}
```

4. Responses: `200` (received), `202` (received, key validation pending), `400` (bad format), `403` (key not valid), `422` (URLs don't belong to the host, or the key doesn't match), `429` (too many requests). A 200 only means "received". It doesn't mean "indexed".
5. Ping on **real** changes only: create, meaningful update, delete (also submit deleted URLs so they're dropped). One submission is shared with all participating engines.
6. Platform support: many CMSs and plugins have it built in (WordPress plugins, Cloudflare Crawler Hints, Wix and others). Check before you build it yourself.

Use `python scripts/indexnow.py --host www.example.com --key <key> --urls changed.txt` (it checks the key file first).

## 3. Google: getting new or changed pages crawled

- Google has no general push API. The Indexing API is officially only for `JobPosting` and `BroadcastEvent` pages, so don't misuse it.
- What works: accurate `<lastmod>` in a submitted sitemap, internal links from frequently crawled pages (home, hubs), and URL Inspection → "Request indexing" for a handful of priority URLs.
- Crawl budget only matters for very large sites (hundreds of thousands of URLs or more) or ones that change fast. For those, reduce duplicate and parameter URLs, fix soft 404s, keep the server fast, and stay free of 5xx errors.

## 4. Diagnosing "not indexed"

| Search Console status | Usual cause | Fix |
|---|---|---|
| Discovered – currently not indexed | Google knows the URL but hasn't crawled it yet (crawl demand or capacity) | Internal links, sitemap, server speed, content quality |
| Crawled – currently not indexed | Crawled and judged not worth indexing (thin, duplicate, low value) | Improve or merge the content; check the canonical |
| Duplicate, Google chose different canonical | Signals conflict | Align canonical, internal links, sitemap and redirects |
| Excluded by noindex | Directive present | Remove it if the page should be indexed (check the HTTP header too) |
| Blocked by robots.txt | Disallow rule | Fix robots.txt. Use noindex if the goal is de-indexing. |
| Soft 404 | 200 status on an empty or not-found page | Return 404/410, or add real content |
| Server error (5xx) / Redirect error | Infrastructure | Fix the server, CDN or redirect chains |

Bing Webmaster Tools has equivalent URL Inspection and Site Scan tools. Check both, because they disagree more often than you'd expect.

## 5. Minor engines and AI-adjacent indexes

- **DuckDuckGo, Ecosia, Yahoo:** mostly Bing results plus their own signals. Being in Bing covers them.
- **Brave Search:** its own independent index, and licensed to some AI products through its API. It has no submission console, so it relies on links and crawlability.
- **Apple (Applebot):** Spotlight, Siri and Safari suggestions. Allow `Applebot` and keep Apple Business Connect current.
- **Yandex / Naver / Seznam:** they consume IndexNow. Register only if you target those markets.

## Sources

- Search Console: https://search.google.com/search-console/about
- Bing Webmaster Tools: https://www.bing.com/webmasters/
- Bing AI Performance (Feb 2026, updated Jun 2026): https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview
- IndexNow: https://www.indexnow.org/documentation, https://www.indexnow.org/faq
- Google Indexing API scope: https://developers.google.com/search/apis/indexing-api/v3/quickstart
- Page indexing report: https://support.google.com/webmasters/answer/7440203
- Crawl budget: https://developers.google.com/search/docs/crawling-indexing/large-site-managing-crawl-budget
