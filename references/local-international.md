# Local (geographic) and international SEO

"Geo" is ambiguous. In this skill **GEO = generative engine optimization**, and **local SEO = geographic search**. They overlap: AI answers to "near me", "in <city>" or "delivers to <pincode>" questions lean on local entity data.

Verified 2026-11-29.

## Part A — Local SEO

### Ranking inputs Google documents for local results

Google describes three groups of factors: **relevance** (how well the profile matches the query), **distance** (from the searcher or the named location) and **prominence** (how well known the business is: reviews, links, articles, directories). You can influence relevance and prominence. You can't influence distance, apart from having real locations.

### Checklist

1. **Google Business Profile** fully completed: correct primary category plus a few secondary ones, hours (including special hours), services or products with descriptions, attributes, photos, a booking or quote link, and review responses. Keep it current, since Google's AI guide points to Business Profile data for AI features.
2. **Bing Places** and **Apple Business Connect**, with identical data.
3. **NAP consistency** across the site, schema, profiles and directories.
4. **Location pages:** one per real location (or per genuinely distinct service area). Each needs unique content: address, map, hours, staff, local inventory or services, local case studies, parking or access details, and area-specific FAQs. Add `LocalBusiness` schema with `parentOrganization`.
5. **Service-area businesses:** hide the address in GBP if you don't serve customers there, define service areas, and create area pages only when you have real, specific content for the area. **Doorway pages** (city-name swaps on the same text) break spam policy.
6. **Local reviews** that mention the service and the area, naturally (see `offsite-entity.md`).
7. **Local citations:** the main national and local directories, chambers of commerce and industry associations.
8. **Serviceability answers:** state delivery zones, pincodes or cities, lead times and minimum order values on the page in plain text, so assistants can answer "do they deliver to X?".

### Measuring local

GBP Performance (searches, calls, direction requests, website clicks), Search Console filtered to local landing pages, and call or form tracking per location. A geo-grid rank tracker is optional.

## Part B — International SEO

### URL structure (choose one and record it as an ADR)

| Option | Example | Pros | Cons |
|---|---|---|---|
| ccTLD | `example.de` | Strongest country signal | Separate authority and costs |
| Subdirectory | `example.com/de/` | Shares authority, simple | Needs hreflang and good internal linking |
| Subdomain | `de.example.com` | Separate hosting possible | Weaker consolidation |
| Parameters (`?lang=de`) | — | — | **Not recommended** |

Don't auto-redirect by IP or `Accept-Language`. Googlebot crawls mostly from the US, so it would only ever see one version. Show a dismissible suggestion banner instead.

### hreflang

- Each language/region version lists **all** versions **including itself**. Annotations must be **reciprocal**, or they're ignored.
- Codes: ISO 639-1 language (`en`), optionally plus ISO 3166-1 alpha-2 region (`en-IN`). A region alone (`IN`) is invalid. `en-UK` is wrong; use `en-GB`.
- Add `x-default` for the fallback or selector page.
- Each version's canonical must point to itself, not to another language.
- Implement in the HTML `<head>`, in HTTP headers (for non-HTML files) or in the sitemap with `xhtml:link`. Pick one method.

```html
<link rel="alternate" hreflang="en-in" href="https://www.example.com/en-in/" />
<link rel="alternate" hreflang="hi-in" href="https://www.example.com/hi-in/" />
<link rel="alternate" hreflang="en-us" href="https://www.example.com/en-us/" />
<link rel="alternate" hreflang="x-default" href="https://www.example.com/" />
```

`scripts/site_audit.py` checks reciprocity and code validity across crawled pages.

### Content

- Translate and **localise**: currency, units, pricing, shipping, legal terms, local proof (customers, certifications) and local search vocabulary. Run separate keyword research per market (see `keyword-research.md`).
- Machine translation must be reviewed. Unreviewed scaled translation can count as low-value content.
- Set the `lang` attribute on `<html>`.
- Bing treats hreflang as a weaker signal and also reads the `content-language` meta/header and the `lang` attribute. Set them consistently.

## Sources

- Improve your local ranking on Google: https://support.google.com/business/answer/7091
- Business Profile guidelines: https://support.google.com/business/answer/3038177
- Doorway pages (spam policies): https://developers.google.com/search/docs/essentials/spam-policies#doorways
- Managing multi-regional and multilingual sites: https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites
- Localized versions (hreflang): https://developers.google.com/search/docs/specialty/international/localized-versions
- Bing Webmaster Guidelines: https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a
