# Content that gets found, trusted and cited

Replaces the v1 `citation_triggers.md`. The v1 advice ("Updated [Month Year]" in titles, keyword density, platform-specific formatting) was not supported by platform documentation and has been removed.

What platforms actually say: Google's AI guide asks for **unique, non-commodity, people-first content** drawn from first-hand knowledge, organised for readers with clear headings. It says no special chunking, page length, phrasing or schema is needed for AI features. Everything below follows from that, plus the answerability gate (G3).

Verified 2026-11-29.

## 1. Non-commodity content

"Commodity" content restates what's already everywhere. Google's example: a summary of existing advice. Non-commodity content adds something only you can provide:

- **First-hand experience:** you tested it, installed it, sold it or repaired it. Show photos, measurements and results.
- **Proprietary data:** your prices, lead times, failure rates, survey results, aggregated (anonymised) order data.
- **Specific expertise:** standards, edge cases, trade-offs, "when not to buy this".
- **Local or niche specifics:** serviceability, regulations, suppliers, conditions in your market.

Test (Google's): *"Is this content that my visitors would find satisfying?"*

## 2. Answerability: make facts extractable

For each priority query (from `QUERY-MAP.md`):

1. **State the answer plainly near the top** of the relevant section, then support it. This is good writing, not an AI trick.
2. **Make the facts explicit**: numbers with units, dates, prices with currency and tax status, sizes, compatibility, service areas, lead times, minimums, conditions. An assistant can't cite a fact that exists only in an image, a PDF or a JS widget.
3. **Scope and freshness**: "Prices valid for orders shipped within India, as of Nov 2026". Update when facts change, and change `dateModified` only then.
4. **Name things consistently**: the same product or service name everywhere, matching schema and feeds.
5. **Use structure where it helps readers**: descriptive headings, short paragraphs, lists for steps, tables for comparisons and specs. Keep it natural. There's no ideal length, and you don't need to "chunk" for AI.
6. **Handle unknowns honestly**: "Delivery in 24h is available only in Mumbai; elsewhere, request a quote". Assistants repeat what you say, so wrong confidence turns into wrong answers about you.

## 3. Trust signals (E-E-A-T in practice)

- **Who:** a real author or organization, with author pages that show credentials and experience, plus About, Contact and physical address where relevant.
- **Evidence:** cite primary sources (standards bodies, regulations, manufacturer specs, studies) with links. Show test methods.
- **Transparency:** pricing, policies, conflicts of interest, affiliate disclosures, AI-assistance disclosure where users would expect it.
- **Consistency:** the same facts on-site, in schema, in feeds and in third-party profiles (see `offsite-entity.md`).
- **Maintenance:** remove or update outdated pages, and redirect retired products to the closest alternative or category.

YMYL topics (health, finance, safety, legal) need the highest standard: qualified authors, review dates, citations.

## 4. Page types that work for discovery + AI answers

| Page type | Must contain |
|---|---|
| Product | Name, key specs table, price/availability (or a quote path), MOQ, delivery areas and times, images, documents (datasheets as HTML plus PDF), compatible items, FAQs from real customer questions |
| Category / collection | Short intro on how to choose, filters with indexable URLs only for real demand, comparison table of top items |
| Service | Problem → approach → scope → areas served → pricing model → proof (cases, certifications) → how to start |
| Location | Real local details (see `local-international.md`) |
| Comparison ("X vs Y") | Honest criteria, a table, who each option suits, and your own position disclosed |
| Guide / how-to | Steps, required tools or materials, safety notes, original photos or video |
| Case study / portfolio | Context, constraints, your contribution, architecture or method, measurable outcome, evidence, confidentiality respected |
| Glossary / definitions | One concept per entry, linking to the deeper pages |
| Original research | Method, sample, dates, downloadable data, quotable key findings |

## 5. Anti-patterns

- Pages for every keyword variant or city with swapped words (scaled content abuse, doorway pages).
- AI-generated text published without expert review or added value.
- Hidden text, keyword stuffing, fake "Updated today" dates, fake reviews or testimonials.
- Facts only inside images, PDFs, carousels or client-rendered widgets.
- Thin category pages with no text that duplicate filter combinations.
- "Ultimate guides" that restate competitors with no new information.

## 6. Refresh loop

Monthly: check Search Console and Bing AI Performance for pages losing impressions, queries where you show but don't get clicks, and grounding queries you're cited for but don't fully answer. Update the facts, add missing sub-answers, and improve or merge weak pages. Log the changes in `CHANGELOG.md` with dates so they can be evaluated (`evaluation.md`).

## Sources

- Generative AI optimization guide: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Creating helpful, reliable, people-first content: https://developers.google.com/search/docs/fundamentals/creating-helpful-content
- Using generative AI content: https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
- Spam policies: https://developers.google.com/search/docs/essentials/spam-policies
- Search Quality Rater Guidelines (E-E-A-T): https://services.google.com/fh/files/misc/hsw-sqrg.pdf
