# Off-site footprint: entity, profiles, mentions and links

AI answers about brands, products and local services draw heavily on what **other** sites say. Google's AI guide notes its generative features "can show what's being said about products and services across the web", meaning blogs, videos and forums. It also warns that chasing **inauthentic** mentions isn't helpful. The goal is a consistent, verifiable entity that real third parties talk about.

Verified 2026-11-29.

## 1. Entity foundation (do first)

1. **One canonical identity.** Decide the exact legal name, brand name, logo, short description (about 160 characters) and long description (about 750 characters), founding date, HQ address, primary phone, primary email and category. Store them in `BUSINESS.md` and reuse them everywhere, word for word.
2. **On-site entity home:** an About page and a Contact page with that same data, plus `Organization` JSON-LD with a stable `@id` and a `sameAs` list (see `schema-catalog.md`).
3. **Consistent NAP** (name, address, phone) on the site footer, schema, Google Business Profile, Bing Places, Apple Business Connect, social profiles and directories. Inconsistent NAP splits the entity.

## 2. Profiles to claim (priority order)

| Profile | Applies to | Notes |
|---|---|---|
| Google Business Profile | Any business that serves customers in person or in a service area | Primary category matters most. Real address, or a service area with the address hidden. Hours, services/products, photos. Answer reviews. **No keywords stuffed into the business name.** Google's AI guide says to keep Business Profile current. |
| Bing Places | Same | Feeds Bing, Copilot, and maps used by other assistants. You can import from GBP. |
| Apple Business Connect | Same | Apple Maps, Siri, Spotlight |
| Google Merchant Center | Anyone selling products | Free listings and Shopping. Products in AI Mode. |
| LinkedIn company page | B2B, services, employers | Strong `sameAs` target |
| YouTube channel | Anyone with video | Video is surfaced inside AI answers and SERPs |
| Industry directories and marketplaces | B2B (IndiaMART, TradeIndia, Thomasnet, Kompass, etc.), local (Justdial, Yelp), SaaS (G2, Capterra), developer (GitHub) | Pick the few your buyers actually use. Quality over quantity. |
| Wikidata | Organizations or people with independent, verifiable references | Add an item only if it meets Wikidata's notability policy. It feeds knowledge graphs. Never create self-promotional entries without sources. |
| Wikipedia | Only if notable by Wikipedia's standards with independent coverage | Don't write your own article (conflict of interest). Earn coverage first. |
| Crunchbase / OpenCorporates / registries | Companies | Corroborate legal identity |

## 3. Reviews

- Ask every real customer, through compliant channels (GBP review link, post-purchase email). **Never buy, gate (ask only happy customers) or incentivise reviews.** That breaks Google and FTC rules and many local laws.
- Respond to reviews, including negative ones, factually and politely.
- Show third-party reviews on your site only with permission and attribution. Mark them up only where the type is eligible (product reviews yes; self-serving LocalBusiness/Organization reviews no).
- Review volume, recency and content (which services or products get mentioned) inform local and AI answers.

## 4. Earned mentions and links (digital PR)

What reliably earns real third-party coverage:

- **Original data:** surveys, pricing indices, benchmark tests, anonymised aggregate data from your own operations.
- **Expert commentary:** answer journalist requests (Qwoted, Featured, Help a B2B Writer, local press), give talks, write guest articles for respected trade publications.
- **Useful free tools:** calculators, spec sheets, compliance checklists.
- **Partners and suppliers:** manufacturer "where to buy" pages, distributor listings, customer case studies (with permission), association memberships.
- **Community:** genuine participation in Reddit, Stack Exchange, Quora, industry forums and Discords. Disclose affiliation. Help first. Never astroturf.

Avoid: paid links without `rel="sponsored"`, private blog networks, mass directory submissions, link exchanges, AI-spun guest posts, fake "best X" listicles about yourself on sites you control. Google's spam policies cover link schemes and site-reputation abuse, and AI surfaces inherit those systems.

## 5. Brand-query hygiene

Search your brand on Google, Bing, ChatGPT, Claude, Perplexity and Gemini (see `evaluation.md` for the protocol), and fix what you find:

- Wrong facts (old address, discontinued products) → correct the source page, profile or directory, then the on-site entity data.
- Confusion with a similarly named entity → stronger disambiguation: a distinctive `alternateName`, location in your descriptions, a full `sameAs` list, and a Wikidata item if eligible.
- No coverage → you need more entity evidence (profiles, mentions, reviews). On-site tweaks alone won't fix it.

## 6. Social and video

- Keep public profiles with consistent name, logo and link to the site. They act as `sameAs` corroboration and are crawled.
- **YouTube:** descriptive titles, full descriptions, chapters, captions and a link back. Google's AI guide notes AI features can bring in relevant images and video.
- Short-form platforms (Instagram, TikTok, LinkedIn) are discovery channels in their own right. Treat them as distribution, not ranking factors.

## 7. Measuring it

- Branded search impressions (Search Console, Bing WMT).
- Unlinked brand mentions (Google Alerts, Talkwalker, Brand24, Ahrefs or Semrush mention tracking).
- Referring domains and their relevance (any backlink tool).
- Review count, rating and response rate per profile.
- AI brand-query accuracy across assistants (`evaluation.md` prompt suite).

## Sources

- Google generative AI optimization guide (mentions, Business Profile, Merchant Center): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Business Profile guidelines: https://support.google.com/business/answer/3038177
- Bing Places: https://www.bingplaces.com/
- Apple Business Connect: https://businessconnect.apple.com/
- Google spam policies (link spam, site reputation abuse, scaled content): https://developers.google.com/search/docs/essentials/spam-policies
- Google review policies: https://support.google.com/contributionpolicy/answer/7400114
- FTC rule on fake reviews (16 CFR Part 465, 2024): https://www.federalregister.gov/documents/2024/08/22/2024-18519/trade-regulation-rule-on-the-use-of-consumer-reviews-and-testimonials
- Wikidata notability: https://www.wikidata.org/wiki/Wikidata:Notability
