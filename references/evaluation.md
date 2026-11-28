# Evaluation and measurement

Baseline before you change production. Segment by brand/non-brand, intent, geography, device and template where it matters. Record dates, sources, denominators and attribution limits.

- **Leading indicators:** impressions, clicks, CTR, index coverage, query mix, AI citations, bot crawl activity.
- **Outcomes:** qualified leads, accepted quotes, orders, conversion rate, contribution margin, repeat purchase.

A ranking or a citation is not proof of revenue.

Verified 2026-11-29.

## 1. Evidence states (report each one separately)

`implemented` → `deployed` → `crawlable` (bot_access OK) → `crawled` (logs / URL Inspection) → `indexed` (Search Console / Bing) → `shown` (impressions) → `cited` (AI Performance / prompt suite) → `clicked` (analytics) → `converted` (CRM / orders).

Never report a later state based on evidence for an earlier one.

## 2. Search engines

| Source | What to pull | Notes |
|---|---|---|
| **Google Search Console** | Performance (queries, pages, countries, devices). Page indexing. Core Web Vitals. URL Inspection for priority URLs. Generative AI performance report where available. | AI Overviews and AI Mode traffic is counted in Performance under the "Web" search type. Clicks from AI Overviews show up in GA4 as Organic Search. |
| **Bing Webmaster Tools** | Search Performance, Index/URL Inspection, Site Scan, **AI Performance** (total citations, cited pages, grounding queries, intents/topics, citation share) | AI Performance covers Copilot, Bing AI summaries and select partners. It shows citations, not clicks. |
| **Merchant Center** | Product performance and diagnostics | Commerce only |
| **Business Profile / Bing Places** | Searches, calls, directions, website clicks | Local only |

Export monthly and keep a dated CSV in the project (`EVALS.md` links to it). Search Console keeps 16 months of data.

## 3. Analytics: AI referral traffic

- **GA4 has an "AI Assistant" default channel** (added May 2026). Sessions from recognised AI referrers get medium `ai-assistant` and campaign `(ai-assistant)`. Google's definition names ChatGPT, Gemini, DeepSeek, Copilot and Grok, and **excludes Google AI Overviews and AI Mode**, which stay in Organic Search.
- Some assistants aren't recognised (Perplexity and Claude often land in Referral), and some ChatGPT sessions arrive tagged `utm_source=chatgpt.com` with medium `(none)`/`(not set)`. So **also build a custom channel group** (placed above Referral) with *Source matches regex*:

```
(^|\.)(chatgpt\.com|chat\.openai\.com|openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|bard\.google\.com|copilot\.microsoft\.com|edgeservices\.bing\.com|meta\.ai|chat\.deepseek\.com|deepseek\.com|grok\.com|x\.ai|you\.com|phind\.com|chat\.mistral\.ai|poe\.com)$
```

  Don't restrict medium. ChatGPT's `utm_source=chatgpt.com` arrives with medium `(none)`.
- **Treat it as an undercount.** Mobile apps and copy-pasted links often send no referrer and land in Direct.
- Build conversions per channel (leads, quotes, orders) and compare AI Assistant vs Organic on engagement and conversion rate, not just sessions.
- Other analytics tools: apply the same referrer list. Server logs (§4) are the ground truth for bot visits, not human visits.

## 4. Server/CDN logs: AI bot activity

`python scripts/log_analyzer.py access.log [more.log.gz] --verify-dns` classifies hits by bot (search, training, user-fetch), status code, top paths, and robots-blocked or error responses. It also flags **spoofed** Googlebot/bingbot hits (reverse-DNS verified with `--verify-dns`) and shows AI referral clicks (human visits with AI referrers).

What to look for:
- Search/answer bots (OAI-SearchBot, Claude-SearchBot, PerplexityBot, bingbot) getting **403/429/5xx** → WAF or rate-limit problem (gate G2).
- User-fetch bots (ChatGPT-User, Claude-User, Perplexity-User) hitting pages → people asking assistants about those pages right now.
- Priority pages never fetched by any search bot → a discovery problem (links, sitemap, IndexNow).
- Training bots consuming bandwidth → a policy decision (ADR), not an SEO problem.

Most CDNs (Cloudflare, Fastly, Akamai, Vercel) can export logs, and many have AI-crawler dashboards. Wix, Shopify and similar hosts generally don't expose raw logs. Use their bot or traffic reports where available, and fall back to the prompt suite.

## 5. AI answer evaluation (prompt suite)

Use `templates/prompt-suite.csv`. Aim for 20–60 prompts, fixed for the whole quarter:

| Category | Example (B2B supplies) | Measures |
|---|---|---|
| Unbranded discovery | "Where can I buy nitrile gloves in bulk in Pune?" | Mentioned? Cited? Position? |
| Category / best-of | "Best suppliers of industrial PPE in Maharashtra" | Mentioned, rank among competitors |
| Comparison | "Example Industrial vs <competitor> for safety boots" | Accuracy, fairness |
| Entity facts | "Who is Example Industrial? Where are they located?" | Factual accuracy (NAP, offer) |
| Serviceability | "Does Example Industrial deliver to Nashik? Minimum order?" | Correct conditions stated |
| Product facts | "What thickness are Example's nitrile gloves?" | Fact extraction from your page |
| Transactional | "Order 50 boxes of size M nitrile gloves" | Correct URL / path to buy |

Protocol:

1. Run each prompt on each surface you care about (ChatGPT with search, Claude with web search, Perplexity, Gemini, Copilot, Google AI Mode / AI Overviews) in a **logged-out or clean session**, with locale and location recorded.
2. Record: date, surface and model/mode, prompt, whether the brand was mentioned (Y/N), whether your URL was cited (Y/N + which), whether the facts were correct (Y/N/partial), competitors mentioned, and the answer excerpt (short).
3. **Repeat each prompt 3×** (answers are non-deterministic). Report rates as numerator/denominator, never single anecdotes.
4. Score: mention rate, citation rate, factual accuracy rate, actionability (correct next step) rate, broken down by category and surface.
5. Distinguish "not mentioned", "mentioned wrongly" and "surface unavailable / no web search".
6. Re-run monthly and after major releases. Store the runs under `evals/YYYY-MM.csv`.

Don't infer ranking factors from small samples. Don't buy tools that claim access to internal AI ranking metrics; Google's guide warns about these. Third-party AI-visibility trackers are useful for scale only if their prompt set and method are transparent.

## 6. Experiment discipline

- Change one thing per page group where you can, and keep a control group of similar pages.
- Clearly label observational before/after comparisons. Account for seasonality, promotions, algorithm updates (check the Google Search Status Dashboard), deployments and tracking changes.
- Give changes time. Recrawling takes days to weeks, and Google notes that a recrawl can take "days to months".
- Log every change with its date in the project `CHANGELOG.md`, and link it to the evaluation that tested it.

## 7. Technical verification checklist (per release)

Raw HTML and rendered DOM, HTTP status and redirects, canonical, robots (meta, header and robots.txt per bot), sitemap membership, internal links, structured data validity and visible-content match, Core Web Vitals. Publish a test page to confirm it reaches the sitemap and IndexNow without a rebuild. Test checkout, lead and quote flows and analytics event deduplication (with permission, and without real purchases or messages).

Tools: `site_audit.py`, `bot_access.py`, `schema_validate.py`, `log_analyzer.py`.

## Sources

- AI features and Search Console reporting: https://developers.google.com/search/docs/appearance/ai-features
- Generative AI optimization guide (measurement, third-party tools): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Search Console performance report: https://support.google.com/webmasters/answer/7576553
- GA4 default channel group (AI Assistant): https://support.google.com/analytics/answer/9756891
- GA4 custom channel groups: https://support.google.com/analytics/answer/13051316
- OpenAI publisher FAQ (`utm_source=chatgpt.com`): https://help.openai.com/en/articles/12627856-publishers-and-developers-faq
- Bing AI Performance: https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview
- Bing AI visibility insights (Jun 2026): https://blogs.bing.com/search/June-2026/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare
- Verifying Googlebot: https://developers.google.com/crawling/docs/crawlers-fetchers/verify-google-requests
- Google Search Status Dashboard: https://status.search.google.com/
