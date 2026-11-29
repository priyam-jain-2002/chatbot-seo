# Implementation playbooks

Pick the business playbook and the platform playbook that apply. Each one assumes the gates (`gates.md`) and the reference files.

## Business playbooks

### Headless commerce
Treat the commerce backend as the source of truth for the catalogue and operations. Keep stable product and category routes, canonical URLs, crawlable navigation, accurate Product/Offer data, identifiers (GTIN/MPN/SKU), images, availability, shipping and returns (organization-level policy markup plus Merchant Center). Reconcile price and inventory across storefront, backend, feeds and schema. Server-render or prerender product, category and content routes, and make sure new products reach the sitemap and IndexNow on publish without a rebuild. Decide which faceted URLs are indexable (`technical-seo.md` §7). Verify feed acceptance separately from storefront SEO. Test redirect migrations and the checkout handoff. Headless is not automatically better for SEO; it's only as good as its rendering and routing.

### B2B supply / distribution
Describe your role accurately: distributor, supplier, manufacturer or reseller. Map procurement questions to specs, standards and certifications (verified), pack sizes, MOQ, quote paths, service areas, delivery terms and lead times, all stated in page text and in `Offer.eligibleQuantity` where priced. A minimum checkout value may be intentional. Preserve it, and make it clear plus easy to build a basket, rather than removing it to lift raw conversion. Don't promise availability or delivery you can't guarantee. Route uncertain cases to a quote. Claim industry directories that buyers actually use (`offsite-entity.md`).

### Service business
Map buyer problem × industry × location × service to real capabilities, proof and a clear enquiry path. Create distinct regional pages only when the service or content genuinely differs (`local-international.md`). Use the Business Profile plus LocalBusiness/Service schema. Track qualified enquiries and accepted quotes, not just form submissions.

### Portfolio and expertise
Map non-brand role, skill and problem queries to case studies with context, contribution, architecture, trade-offs and evidence-backed impact. Protect employer and client confidentiality. Use Person/ProfilePage schema with `sameAs` (LinkedIn, GitHub, publications). Make project and article routes indexable on their own, with sitemap updates on publish. An `llms.txt` file is optional extra material, never a substitute for HTML, links or a sitemap.

### Publisher / content site
Use Article schema with real authors, a topic hub structure, original reporting or data, honest dates, image and video SEO, and Google News / Discover eligibility where relevant. Choose a training-bot policy deliberately (`ai-crawlers.md` policy B is common).

### SaaS / developer product
Docs on crawlable HTML routes (not just a JS app), versioned URLs with canonicals, SoftwareApplication schema, comparison and integration pages, changelog pages. `llms.txt` plus Markdown docs are reasonable here, because coding agents read them. Consider an MCP server for docs.

### Answerability (all sites)
For each target query, list the facts it needs, the authoritative source, the public URL, the freshness requirement and any unsupported claims. Example: *"Can a supplier deliver 500 certified items to my facility tomorrow?"* needs quantity, specification, current availability, destination, delivery cutoff and certification evidence. If that isn't available, say plainly that confirmation is required and route to a quote. Never invent an answer to satisfy a query.

## Platform playbooks

Platform behaviour changes, so check the current platform help before acting.

### Wix (Wix Editor / Wix Studio / Wix headless)
Verified against the Wix Help Center on 2026-11-29.
- **Dashboard → SEO & GEO → Tools and settings.** Contains the Robots.txt Editor, SEO Settings by page type (title/description/robots-meta/markup patterns with variables) and the SEO Setup Checklist.
- **robots.txt:** Wix's default allows all bots. Wix's own "block AI crawlers" help example lists `ChatGPT-User` and a non-standard `BingAI` token. Don't copy it blindly. Blocking `ChatGPT-User` reduces ChatGPT visibility, and `BingAI` isn't a documented user agent. Use the policy templates in `ai-crawlers.md` instead.
- **Sitemap:** automatic sitemap index at `/sitemap.xml` with per-app sitemaps (Stores, Blog…), images and Wix-managed `lastmod`. **Changing a page's canonical can drop it from the sitemap.** Re-check after canonical edits.
- **Search Console:** connect through the SEO Setup Checklist (needs a Premium plan plus a connected domain). Wix then submits the sitemap automatically. Add Bing Webmaster Tools by importing from Search Console or with a meta-tag verification.
- **IndexNow:** automatic on Premium plans. Wix pings IndexNow on page changes, so no key file is needed.
- **Structured data:** preset markups for Stores products, Bookings services, Blog posts and Events, editable per page type with variables. AI-generated markup is available for Blog posts. Manual JSON-LD can be added per page. Check presets plus manual blocks for duplicates and missing `shippingDetails`/`hasMerchantReturnPolicy` (`schema_validate.py`). Wix preset markup also feeds Wix's **NLWeb** integration for AI agents (`agent-readiness.md`).
- **Robots meta:** per page or per page type: `noindex`, `nosnippet`, `max-snippet`, `max-image-preview` and more. `nosnippet` also removes the page from AI-feature snippets, so don't set it site-wide.
- **Velo / custom code:** content injected by client-side code after load may be missing from the raw HTML. Prefer dataset-bound elements and verify with `bot_access.py`.
- **Wix headless** (Wix backend with your own frontend): you own rendering, routes, sitemap, robots and schema. Apply the headless commerce playbook.

### Shopify
- `robots.txt.liquid` for custom rules. Auto-generated `/sitemap.xml` index. Canonicals on product variants and collection-scoped product URLs (`/collections/x/products/y` canonicalises to `/products/y`, so link to the canonical form).
- Theme JSON-LD is often incomplete or duplicated by apps. Audit it and add `shippingDetails`/`hasMerchantReturnPolicy` or configure them in Merchant Center and Search Console.
- Filter and search URLs: keep them non-indexable unless there's demand. Headless (Hydrogen): you own SSR, sitemap and schema.

### WordPress
- One SEO plugin (Yoast, Rank Math or SEOPress) for titles, canonicals, sitemaps and schema. Don't stack plugins that each output a graph.
- Check "Discourage search engines" is **off** in production. Use IndexNow through a plugin or the Bing plugin. Disable or noindex thin attachment, tag and author archives if they're unused.
- Caching and security plugins (Wordfence, Cloudflare) can block bots. Run `bot_access.py`.

### Where SEO lives in the code

| Framework | Titles / meta / canonical | robots.txt | Sitemap | JSON-LD | Rendering to check |
|---|---|---|---|---|---|
| Next.js (App Router) | `metadata` / `generateMetadata` in `layout.tsx` / `page.tsx` (`alternates.canonical`, `metadataBase`) | `app/robots.ts` | `app/sitemap.ts` | `<script type="application/ld+json">` in a server component | SSG/ISR/SSR, not `"use client"`-only pages |
| Next.js (Pages Router) | `next/head` per page, `_document`/`_app` | `public/robots.txt` or a route | `next-sitemap` or `pages/sitemap.xml.ts` | `next/head` script | `getStaticProps` / `getServerSideProps` |
| Astro | `<head>` in `src/layouts/*.astro` (`Astro.site` for absolute URLs) | `public/robots.txt` or `src/pages/robots.txt.ts` | `@astrojs/sitemap` (needs `site` in `astro.config`) or an endpoint | `<script type="application/ld+json" set:html={JSON.stringify(...)}/>` in the layout/page | static or `output: "server"`; islands shouldn't hold primary content |
| Nuxt | `useSeoMeta` / `useHead`, `nuxt.config` `app.head` | `@nuxtjs/robots` or `public/` | `@nuxtjs/sitemap` | `useHead({ script: [{ type: "application/ld+json" }] })` | SSR/SSG (`nuxi generate`), not `ssr: false` |
| SvelteKit | `<svelte:head>` in `+page.svelte` / `+layout.svelte` | `static/robots.txt` | `src/routes/sitemap.xml/+server.ts` | `<svelte:head>` script | `prerender` / SSR, not `ssr = false` |
| Remix / React Router | `meta` export per route | `public/` or a resource route | resource route | `meta` or route component script | SSR by default |
| Gatsby | Head API (`export const Head`) | `gatsby-plugin-robots-txt` | `gatsby-plugin-sitemap` | Head API script | SSG |
| Vite + React/Vue SPA | `react-helmet-async` / `@unhead` (client-only!) | `public/robots.txt` | build script | injected client-side (invisible to most AI fetchers) | **Needs prerendering or SSR**. A pure SPA fails G2 for AI fetchers. |
| Wix headless / Shopify Hydrogen | Framework above + platform data | as framework | as framework, from the platform's catalogue API | as framework, from product data (price **and currency**, images) | as framework |

Check `site` / `metadataBase` / base-URL config first: wrong or missing values produce relative or localhost canonicals and sitemap URLs.

### Next.js / React / Vue / other JS frameworks
- Use SSR, SSG or ISR for indexable routes. Use the App Router `metadata` / `generateMetadata` for titles, canonicals and OG tags. Use `app/sitemap.ts` and `app/robots.ts` (or the framework equivalents) generated from the content source, with `lastmod` taken from content timestamps, not build time.
- Render JSON-LD in a server component `<script type="application/ld+json">`.
- Return real 404s (`notFound()`). Avoid client-only data fetching for primary content. Trigger revalidation plus IndexNow on CMS publish webhooks.
- Preview and staging deployments: `X-Robots-Tag: noindex` and authentication. Don't let preview URLs leak into canonicals or sitemaps.

### Static sites (Hugo, Astro, Eleventy, Jekyll)
Usually ideal for crawling. Make sure the sitemap and robots plugins are configured with the production base URL, there's a canonical per page, and the schema partials are filled in from front matter.

## Sources (platforms)

- Wix robots.txt editor: https://support.wix.com/en/article/editing-your-sites-robotstxt-file
- Wix sitemap: https://support.wix.com/en/article/understanding-your-sites-sitemap-file
- Wix IndexNow: https://support.wix.com/en/article/how-wix-uses-indexnow-to-inform-search-engines-about-your-site-changes
- Wix structured data and presets: https://support.wix.com/en/article/adding-structured-data-markup-to-your-sites-pages-2546962, https://support.wix.com/en/article/understanding-preset-markups-for-your-sites-pages
- Wix robots meta tag: https://support.wix.com/en/article/using-the-robots-meta-tag
- Shopify robots.txt.liquid: https://shopify.dev/docs/storefronts/themes/seo/robots-txt
- Next.js metadata, sitemap and robots: https://nextjs.org/docs/app/api-reference/file-conventions/metadata
