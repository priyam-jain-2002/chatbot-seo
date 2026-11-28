# How each AI / search surface finds and cites content

Replaces the v1 `platform_preferences.md`, which described unverified "preferences" (for example, recency titles). This file records only **documented mechanics**: which crawler or index feeds the surface, how to control it, and how to measure it. Platform behaviour changes often, so re-verify before acting.

Verified 2026-11-29.

| Surface | Primary retrieval source | Crawler / control | Measurement |
|---|---|---|---|
| **Google AI Overviews / AI Mode** | Google Search index and ranking systems. Pages must be indexed and snippet-eligible. No extra requirements. | `Googlebot`. Snippet controls (`nosnippet`, `data-nosnippet`, `max-snippet`), `noindex`. Search Console generative-AI toggle (rolling out). | Search Console Performance ("Web" includes AI features), generative AI performance report. GA4 records clicks as Organic Search. |
| **Gemini app** | Google Search grounding plus other Google systems | `Googlebot` for Search grounding. `Google-Extended` limits training and grounding in some non-Search systems. | GA4 AI Assistant channel (gemini.google.com referrals) |
| **ChatGPT search** | OpenAI's own crawl (OAI-SearchBot) plus third-party search providers. A disallowed URL may still appear as a bare link and title; use `noindex` to prevent that. | Allow `OAI-SearchBot` to be eligible. `GPTBot` = training only. `ChatGPT-User` = user fetches (robots.txt may not apply). | Referrals from `chatgpt.com`. ChatGPT adds `utm_source=chatgpt.com` to cited links. GA4 AI Assistant channel. Server logs. |
| **Claude (web search / fetch)** | Anthropic's search indexing (Claude-SearchBot) and live page fetches (Claude-User) | Allow `Claude-SearchBot` and `Claude-User`. `ClaudeBot` = training. | `claude.ai` referrals (often stripped). Logs. |
| **Perplexity** | Its own index (PerplexityBot) plus live fetches | Allow `PerplexityBot`. `Perplexity-User` generally ignores robots.txt. | `perplexity.ai` referrals (usually passed reliably). Logs. |
| **Microsoft Copilot / Bing AI summaries** | Bing index | `bingbot`, IndexNow | **Bing Webmaster Tools AI Performance**: citations, cited pages, grounding queries, intents, citation share |
| **Apple Intelligence / Siri / Spotlight** | Applebot index, Apple Maps (Business Connect) | `Applebot`. `Applebot-Extended` = training opt-out. | Limited. Logs. |
| **Meta AI** | Meta crawlers plus search partners | `meta-externalagent` (training/indexing), `meta-externalfetcher` (user fetches) | `meta.ai` referrals. Logs. |
| **Amazon (Alexa+, Rufus)** | Amazonbot, Amazon catalogue | `Amazonbot`. IndexNow endpoint available. | Logs |
| **Google Shopping / AI Mode shopping** | Merchant Center feeds plus product structured data | Merchant Center, Product/Offer markup, UCP for agentic checkout (select merchants) | Merchant Center performance |
| **Local answers (Maps, "near me")** | Google Business Profile, Bing Places, Apple Business Connect plus web prominence | Profile data, NAP consistency, reviews | GBP Performance, Bing Places stats |

## What's common to all of them

1. Crawlable, server-rendered HTML that the relevant bot is allowed to fetch (`ai-crawlers.md`).
2. Presence in Google and Bing indexes (`engines-and-submission.md`).
3. Clear, specific, verifiable facts on the page (`content-answerability.md`).
4. A consistent entity across the web (`offsite-entity.md`).

## What not to do per platform

- Don't create separate "versions for ChatGPT" or "versions for Perplexity". There's no documented benefit, and it risks duplication or cloaking.
- Don't serve different content to AI user agents than to users (cloaking).
- Don't rely on llms.txt for discovery (`ai-crawlers.md` §6).
- Don't trust tools that claim access to "internal AI ranking metrics". Google's guide warns about these. Use your own repeatable prompt suite (`evaluation.md`).

## Sources

- Google AI features: https://developers.google.com/search/docs/appearance/ai-features
- Google generative AI optimization guide: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- OpenAI crawlers and publisher FAQ: https://developers.openai.com/api/docs/bots, https://help.openai.com/en/articles/12627856-publishers-and-developers-faq
- Anthropic crawlers: https://support.claude.com/en/articles/8896518
- Perplexity crawlers: https://docs.perplexity.ai/guides/bots
- Bing AI Performance: https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview
- GA4 AI Assistant channel: https://support.google.com/analytics/answer/9756891
- Apple: https://support.apple.com/en-us/119829
- Meta: https://developers.facebook.com/docs/sharing/webmasters/web-crawlers
