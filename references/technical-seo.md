# Technical SEO reference

What every public, indexable page needs before content or GEO work can pay off. AI search surfaces sit on top of ordinary search indexes. Google says a page must be **indexed and eligible to be shown with a snippet** to appear in AI Overviews or AI Mode, with "no additional technical requirements". So this file is the foundation for both SEO and GEO.

Verified against official documentation on 2026-11-29. Re-check the linked sources before changing production behaviour.

## 1. Crawl → render → index → serve

Diagnose in this order. A failure at one stage hides everything after it.

| Stage | What must be true | How to check |
|---|---|---|
| Discover | URL is linked from a crawlable `<a href>` on another indexable page and/or listed in a sitemap | Crawl from the home page; sitemap fetch |
| Crawl | robots.txt allows it for the bot in question; server returns 200; CDN/WAF doesn't challenge bots | `curl -A "<bot UA>" -I`; `scripts/bot_access.py` |
| Render | Main content, links, title, canonical and JSON-LD exist in the initial HTML or render reliably without user interaction | Compare raw HTML with the rendered DOM (`scripts/site_audit.py --compare-rendered`) |
| Index | No `noindex` (meta or header), self-referencing or correct canonical, not a soft 404, not a near-duplicate | URL Inspection (Search Console), Bing URL Inspection |
| Serve | Snippet allowed (`nosnippet`/`max-snippet` not over-restrictive), content matches query intent | Search Console performance, AI performance reports |

## 2. HTTP and URL hygiene

- **Status codes:** 200 for live pages. 301/308 for permanent moves. 302/307 only when truly temporary. 404 or 410 for removed content. Never return 200 with a "not found" page (soft 404). Use 503 + `Retry-After` for planned downtime. Long-running 5xx errors reduce crawling.
- **Redirects:** one hop from old URL to final URL. No chains longer than 2 and no loops. Update internal links to point at the final URL instead of leaning on redirects.
- **One canonical host:** pick `https://` plus www or apex and 301 every other variant to it, including trailing-slash and case variants.
- **HTTPS everywhere**, valid certificate, no mixed content.
- **URL design:** stable, readable, lowercase, hyphen-separated. Don't put session IDs in URLs. Use query parameters only for real filters.
- **Content-Type** must match the body (`text/html; charset=utf-8`). Some fetchers reject wrong types.
- **Response size and speed:** Googlebot for Search fetches only the **first 2 MB of each HTML or text resource**, uncompressed and including headers (64 MB for PDFs). The default for Google's other crawlers is 15 MB. Bytes past the cutoff are ignored. Bloated inline base64 images, CSS/JS or mega-menus can push the real content or JSON-LD past the limit. AI fetchers usually have tighter time budgets, so put critical content and markup early.

## 3. The `<head>` checklist

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Primary topic – qualifier | Brand</title>
  <meta name="description" content="One or two sentences that accurately summarise the page and give a reason to click.">
  <link rel="canonical" href="https://www.example.com/exact-canonical-url">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <!-- hreflang only if you serve language/region variants (see local-international.md) -->
  <meta property="og:type" content="website">
  <meta property="og:title" content="...">
  <meta property="og:description" content="...">
  <meta property="og:url" content="https://www.example.com/exact-canonical-url">
  <meta property="og:image" content="https://www.example.com/og/page.jpg">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{ ... }</script>
</head>
```

| Element | Rule | Notes |
|---|---|---|
| `<title>` | Unique per page and describes the page. Put the most important words first. | There's no fixed character limit. Google rewrites titles that are vague, stuffed or don't match the H1. Around 50–60 characters avoids truncation on most desktop results, but that's a display heuristic, not a ranking rule. |
| meta description | Unique, accurate summary. | Not a ranking factor. It affects snippets and clicks. Google may generate its own. |
| canonical | Absolute URL and self-referencing on canonical pages. Only one per page. It must not point to a redirect, a 404 or a noindex page. | Canonical is a hint. Consistent internal links, sitemap URLs and redirects reinforce it. |
| meta robots / `X-Robots-Tag` | `noindex`, `nofollow`, `nosnippet`, `max-snippet:N`, `max-image-preview`, `unavailable_after`. Use the HTTP header for PDFs and other non-HTML files. | A noindex page must stay crawlable (not blocked in robots.txt), or the noindex will never be seen. |
| `data-nosnippet` | Attribute on `span`/`div`/`section` that keeps that text out of snippets and AI features. | Use for legal boilerplate or text you don't want quoted. |
| `lang` + `hreflang` | Declare the page language. Add hreflang clusters for language/region variants. | See `local-international.md`. |
| Open Graph / Twitter | `og:title`, `og:description`, `og:image` (1200×630 recommended), `og:url`. | Used by link previews in chat apps, social networks and some AI tools. Not a Google ranking factor. |
| meta keywords | **Don't bother.** Google has ignored it for search ranking since 2009. | Keywords belong in titles, headings and copy. See `keyword-research.md`. |
| JSON-LD | Must describe visible content. See `schema-catalog.md`. | |

## 4. robots.txt

- It lives at `/robots.txt` on every host and protocol it controls. It has to return 200 (or 4xx if you have none, which means "crawl everything"). A **5xx or timeout on robots.txt makes Google pause crawling the whole site**, then fall back to a cached copy if the errors persist. Monitor it like an outage.
- It controls crawling, **not indexing**. A blocked URL can still be indexed from links, without content. Use `noindex` to keep pages out of the index.
- Don't block CSS, JS or image paths that are needed to render the page.
- Include `Sitemap: https://www.example.com/sitemap.xml` (an absolute URL).
- When a crawler has its own group, it obeys **only** that group, not `*`. So repeat any shared `Disallow` lines in every named group.
- Google supports `*` and `$` wildcards. `crawl-delay` is ignored by Google but honoured by Bing, Yandex and Anthropic.
- AI-bot policy and templates: see `ai-crawlers.md`. Generate one with `scripts/generate.py robots`.

## 5. XML sitemaps

Rules from Google's sitemap documentation:

- At most **50,000 URLs or 50 MB uncompressed** per file. Split larger sets and list the parts in a sitemap index. Gzip is allowed.
- List only **canonical, indexable, 200-status** URLs. No redirects, 404s, noindex pages or parameter duplicates.
- **Google ignores `<priority>` and `<changefreq>`**. It uses `<lastmod>` only when it is consistently and verifiably accurate. Update lastmod only on meaningful changes to main content, structured data or links, never on every deploy.
- Absolute URLs on the same host as the sitemap (or a host verified for cross-submission). UTF-8, entity-escaped.
- Submit in Search Console and Bing Webmaster Tools, and reference the sitemap in robots.txt. Google retired its sitemap ping endpoint in 2023. For Bing and the other IndexNow engines, push changes with IndexNow (see `engines-and-submission.md`).
- Extensions: image (`image:image`), video (`video:video`), news (`news:news`, for Google News publishers only), and `xhtml:link` for hreflang.
- **Dynamic sites:** new pages must reach the sitemap on publish without a rebuild, through a server route, ISR or a regeneration webhook. Test it: publish a test page, then fetch the sitemap.
- Generate or validate with `scripts/generate.py sitemap` and `scripts/site_audit.py`.

## 6. JavaScript and rendering

- Prefer **server-side rendering, static generation or prerendering** for every route you want found. Google renders JavaScript, but it's deferred and resource-limited. **Most AI crawlers and fetchers don't execute JavaScript reliably**, so client-only content is often invisible to them.
- Links must be real `<a href="/path">`. Click handlers on `div`s, `href="#"` or `javascript:` links aren't followed.
- Don't put critical content behind interaction (tabs that load on click, "load more", infinite scroll without paginated URLs, cookie walls).
- Make each view addressable by its own URL with the History API. Never use hash-routing (`/#/page`) for indexable content.
- Soft-404 risk: SPAs often return 200 for missing routes. Return a real 404 status from the server, or at least add `noindex` on the client.
- Test locally before deploying: build and serve a production preview, then run `python scripts/site_audit.py http://localhost:4321/ --site-url https://www.example.com` (dev mode maps your production canonicals, links and sitemap URLs onto the local server).
- Test: `curl` the URL and grep for the H1, main copy, canonical and JSON-LD. If they're missing from the raw HTML, treat AI retrieval as FAIL until proven otherwise.

## 7. Site architecture and internal linking

- Every indexable page should be reachable in a few clicks from the home page, with descriptive anchor text. Orphan pages (linked from nowhere) are a common cause of non-indexing.
- Hubs and clusters: a hub page per core topic, service, category or location, linking to detail pages that link back.
- Breadcrumbs (HTML + `BreadcrumbList` JSON-LD) for hierarchical sites.
- Use `rel="nofollow"`, `rel="sponsored"` or `rel="ugc"` on paid and user-generated outbound links.
- **Faceted navigation (ecommerce):** decide which filter combinations deserve indexable URLs (real search demand). Keep the rest crawl-controlled with robots.txt rules on parameters, or canonical plus noindex, and keep filter links out of plain `<a>` where they would create infinite URL spaces.
- **Pagination:** use plain linked pages (`?page=2`), each with a self-referencing canonical. `rel=prev/next` is no longer used by Google. Don't canonicalise page 2+ to page 1.

## 8. Duplicate and thin content

- Consolidate near-duplicates with 301 or canonical: http/https, www/apex, trailing slash, print views, tracking parameters, sorting parameters.
- Ecommerce variants: either one canonical product URL with variant selection, or separate URLs per variant if each has distinct demand, using `ProductGroup` / `hasVariant` markup.
- Don't publish mass-generated location or "best X in Y" pages with swapped words. Google's AI guide calls creating pages for every question variant a violation of the scaled-content-abuse policy.

## 9. Page experience and Core Web Vitals

Thresholds for "good" at the 75th percentile of real-user data:

| Metric | Good | Poor |
|---|---|---|
| LCP (Largest Contentful Paint) | ≤ 2.5 s | > 4.0 s |
| INP (Interaction to Next Paint) | ≤ 200 ms | > 500 ms |
| CLS (Cumulative Layout Shift) | ≤ 0.1 | > 0.25 |

- Use field data (CrUX, the Search Console Core Web Vitals report) over lab data. `scripts/site_audit.py --psi` pulls both from the PageSpeed Insights API.
- Common fixes: serve the LCP image early (`fetchpriority="high"`, no lazy-loading above the fold, properly sized AVIF/WebP), reserve space for images and embeds (width/height), split long JS tasks, defer third-party scripts.
- Mobile-first indexing: the mobile version is what gets indexed, so content, links and structured data must be on mobile too.
- Interstitials that cover main content on arrival hurt users and rankings.

## 10. Accessibility = machine readability

Semantic HTML (`header`, `nav`, `main`, `article`, real headings in order, `button`, `label`ed inputs, `alt` text) helps screen readers, AI agents reading the accessibility tree, and parsers extracting the main content. Google lists semantic HTML as recommended, not required. See `agent-readiness.md`.

## Sources

- Google Search Essentials: https://developers.google.com/search/docs/essentials
- AI features and your website: https://developers.google.com/search/docs/appearance/ai-features
- Build and submit a sitemap: https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap
- robots.txt spec: https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt
- Robots meta and X-Robots-Tag: https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag
- Canonicalization: https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- JavaScript SEO basics: https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics
- Title links / snippets: https://developers.google.com/search/docs/appearance/title-link, https://developers.google.com/search/docs/appearance/snippet
- Faceted navigation: https://developers.google.com/search/docs/crawling-indexing/crawling-managing-faceted-navigation
- Core Web Vitals: https://web.dev/articles/vitals
- Googlebot byte limits (2 MB HTML / 64 MB PDF): https://developers.google.com/search/blog/2026/03/crawler-blog-post
