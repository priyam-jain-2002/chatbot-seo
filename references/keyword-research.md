# Keyword and query research (search + AI)

Keywords still matter: they're how you learn the **language, intent and volume** of demand. What changed: AI systems understand synonyms, so Google's AI guide says you don't need to rewrite content for AI or cover every long-tail variant, and creating a page per query variant breaks the scaled-content-abuse policy. Research keywords to decide **which pages to build and what they must answer**, not to stuff phrases.

Verified 2026-11-29.

## 1. Workflow

1. **Seed from the business** (`BUSINESS.md`): offers, audiences, regions, problems solved, competitors, the words customers actually use (sales calls, support tickets, reviews, RFQs, site search logs).
2. **Expand with data:**
   - Google Search Console → Performance → Queries (your real impressions, including AI Overviews and AI Mode traffic under "Web").
   - Bing Webmaster Tools → Keyword Research, plus **AI Performance → grounding queries** (the queries Copilot used when citing you).
   - Google Keyword Planner (volume ranges), Google Trends (seasonality, regional interest).
   - Autocomplete, "People also ask", "Related searches" and the follow-up questions shown in AI Mode, Perplexity and ChatGPT.
   - Third-party tools (Ahrefs, Semrush, etc.) for volume, difficulty and competitor gaps.
   - Communities: Reddit, Quora, industry forums. Look at the questions people ask in their own words.
3. **Classify each query:**

| Field | Values |
|---|---|
| Intent | informational · commercial investigation · transactional · navigational · local |
| Funnel stage | problem-aware · solution-aware · vendor-comparison · purchase · post-purchase |
| Entity/topic | the product, service, category or concept |
| Locale | language + market |
| Business value | high / medium / low (would this visitor buy or enquire?) |
| SERP/AI format | what currently shows: products, local pack, video, AI Overview, forum threads, comparison tables |

4. **Cluster by intent, not by string.** If the same results satisfy two queries, they belong on **one page**. Check whether Google ranks the same URLs for both.
5. **Map each cluster to one canonical URL** in `QUERY-MAP.md` (see `decision-system.md`): existing page, new page, or not worth targeting. Record the facts the page must contain so it can answer the cluster (this feeds the G3 answerability gate).
6. **Prioritise** by business value × achievable visibility × effort. Low-volume, high-intent B2B queries ("nitrile gloves bulk supplier Pune") often beat high-volume generic ones.

## 2. Placement (natural, not mechanical)

- Main topic in the `<title>`, H1 and URL slug, said the way users say it.
- Subtopics and real follow-up questions as H2/H3 sections, with direct answers.
- Entities and attributes users compare on (sizes, materials, standards, prices, delivery areas) stated explicitly. Tables help for comparisons.
- Internal links that use descriptive anchors pointing to the canonical page for each cluster.
- **No keyword density targets.** The old audit "density" score is diagnostic only.

## 3. Query fan-out (AI search)

AI Mode and similar systems break a question into several sub-queries ("query fan-out") and assemble the answer from multiple sources. Practical response:

- Make sure the **core page for each topic** covers the obvious sub-questions (cost, comparison, suitability, how-to, risks, local availability) in clearly headed sections.
- Publish **genuinely distinct** supporting pages where a sub-question deserves depth. Don't mass-produce near-duplicates.
- Use Bing grounding queries and the follow-up questions you see in assistants to find sub-questions you're missing.

## 4. Question patterns (prompts for brainstorming)

- **Definition / explanation:** what is X, how does X work, X vs Y difference
- **Selection:** best X for Y, X for [industry/size/budget], is X worth it
- **Specification:** X sizes, X standards (ISO/BIS/ASTM), X compatibility with Y
- **Cost:** X price, X cost per unit, X bulk price, X price in [city]
- **Local/serviceability:** X supplier near me, X delivery [city/pincode], same-day X
- **Problem:** why does X fail, how to fix X, X alternatives
- **Trust:** is [brand] legit, [brand] reviews, [brand] certifications
- **Post-purchase:** how to use, maintain or return X

## 5. Output

Save the research as a sheet or CSV with: query, cluster, intent, stage, locale, volume (range), value, target URL, required facts, status. Re-run it quarterly, or after major SERP changes.

## Sources

- Generative AI optimization guide (mythbusting: rewriting, scaled content): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Scaled content abuse policy: https://developers.google.com/search/docs/essentials/spam-policies#scaled-content
- Search Console performance report: https://support.google.com/webmasters/answer/7576553
- Bing Webmaster Tools AI Performance: https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview
- Google Keyword Planner: https://ads.google.com/home/tools/keyword-planner/
- Google Trends: https://trends.google.com/
- AI Mode and query fan-out (Google, 2025): https://blog.google/products/search/google-search-ai-mode-update/
