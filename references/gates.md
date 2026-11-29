# SEO / GEO release gates

Apply these per representative URL template (home, category, product/service, location, article, case study) and per priority query cohort. Record **PASS, FAIL, UNKNOWN or N/A** with the reason, the evidence (URL, artifact, tool output), a timestamp, an owner and the next action. UNKNOWN is not PASS. A critical failure blocks the affected release. Don't average blockers away.

| Gate | Pass criteria | Evidence / tool | Detail |
|---|---|---|---|
| **G0 Business alignment** | Audience, markets, offers, conversion actions, serviceability and unit economics defined. Constraints recorded. | `BUSINESS.md`, accepted ADRs | `decision-system.md` |
| **G1 Discovery** | The canonical URL is linked from crawlable `<a href>` navigation. It's listed in a valid sitemap (canonical, 200, indexable URLs only; ≤50k URLs/50 MB; honest lastmod). robots.txt is served with a 200, references the sitemap and allows the intended bots. No orphan priority pages. Search Console **and** Bing Webmaster Tools verified, sitemap submitted, IndexNow set up for Bing and partners. | `site_audit.py`, sitemap fetch, Search Console and Bing WMT coverage | `technical-seo.md` §4–5, `engines-and-submission.md` |
| **G2 Retrieval / access** | Googlebot, bingbot, OAI-SearchBot, Claude-SearchBot, Claude-User, PerplexityBot and Applebot (or the set chosen in the AI-crawler ADR) get a 200 with the same main content as a browser. No WAF/CDN challenge, geo wall or login. Main content, links, title, canonical and JSON-LD are present in the **raw HTML**. HTML under 2 MB with content early. | `bot_access.py`, `site_audit.py --compare-rendered`, CDN dashboard, logs | `ai-crawlers.md`, `technical-seo.md` §6 |
| **G3 Indexability & metadata** | Correct status codes and at most one redirect hop. Self-referencing canonical (or deliberate consolidation). No unintended `noindex`/`nosnippet`. Unique, descriptive title and meta description. One clear H1. `lang` set. Valid, reciprocal hreflang where used. Open Graph image present. No soft 404s or parameter duplicates. | `site_audit.py`, URL Inspection | `technical-seo.md` §2–3, `local-international.md` |
| **G4 Answerability** | Every priority query maps to one canonical URL in `QUERY-MAP.md`, and that page states the required facts explicitly in text (with units, currency, scope, date and conditions), handles unknowns honestly and is readable without JS. | Query-to-evidence matrix. Extract answers from the raw HTML without inventing anything. | `content-answerability.md`, `keyword-research.md` |
| **G5 Trust & entity** | Organization/entity data is identical on-site, in schema, in profiles and in directories (NAP). About/Contact/policies exist. Authors are real and credentialed where relevant. Claims are sourced. Structured data is valid **and** matches visible content, with no deprecated-only or fake markup. Business Profile, Bing Places and Apple Business Connect claimed where applicable. | `schema_validate.py`, Rich Results Test, profile review | `schema-catalog.md`, `offsite-entity.md` |
| **G6 Intent & quality** | Each page serves distinct demand with non-commodity value. No doorway pages, scaled near-duplicates, keyword stuffing, fake reviews or inauthentic mentions. AI-assisted content reviewed. | Query/page map, duplicate review, spam-policy check | `content-answerability.md` |
| **G7 Experience & actionability** | Core Web Vitals good at p75 (LCP ≤2.5 s, INP ≤200 ms, CLS ≤0.1) or a remediation plan exists. Mobile parity. The next step (checkout/quote/contact/booking) works end-to-end with semantic, labelled controls. Price, MOQ, service area and delivery terms are clear. | `site_audit.py --psi`, CrUX, manual flow test, accessibility scan | `technical-seo.md` §9, `agent-readiness.md` |
| **G8 Distribution** | Merchant Center feed, local profiles, marketplaces and media channels use consistent identifiers, URLs, prices, availability and policies. Destination diagnostics are clean. | Merchant Center, GBP, feed validation | `offsite-entity.md`, `schema-catalog.md` |
| **G9 Measurement** | Baseline, targets, window and cohorts recorded. Search Console, Bing WMT (including AI Performance) and GA4 (AI Assistant channel plus a custom AI regex group) configured. Conversion events deduplicated. AI-bot log analysis available. A repeatable prompt suite exists. | Analytics config, `EVALS.md`, `log_analyzer.py` | `evaluation.md` |
| **G10 Release integrity** | Migrations have 1:1 redirect maps. Canonical host enforced. New content appears in the sitemap and IndexNow without a rebuild. Cache invalidation and rollback tested. Staging is blocked from indexing (auth or noindex) and production isn't. | `site_audit.py` (`soft_404`, `host_variant_not_redirected`), before/after crawl diff, publish test | `technical-seo.md`, `playbooks.md` |

## Critical blockers (always block a release)

- Unintended `noindex`, `X-Robots-Tag: noindex`, or a robots.txt Disallow on priority pages. robots.txt returning 5xx.
- Search/answer bots chosen in the AI-crawler ADR blocked by the WAF/CDN.
- Priority content missing from the raw HTML (client-only rendering) with no prerendering.
- Broken canonical routes, redirect loops, or production canonicals pointing at staging.
- False or unverifiable claims, fake reviews or misleading structured data.
- Exposure of private data.
- Broken conversion path, or a violation of an accepted business constraint.

Scope non-critical failures explicitly with an owner and a deadline. Never claim indexing, citation or revenue without evidence for that specific state.
