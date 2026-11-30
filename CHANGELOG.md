# Changelog

All notable changes to the Chatbot SEO Optimization Skill will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Described the skill in terms of technical SEO and AI search audit tasks, with an installation command and links to the portfolio guide and skills.sh listing.

## [2.2.0] - 2026-11-29

One prompt does the whole job, including inside a frontend codebase.

### Added
- `scripts/visibility_check.py`: one command. Runs bot checks, then the full audit, then a draft `GATE-REPORT.md` (automated gates scored from evidence; human-judged gates stay UNKNOWN; never PASS when inconclusive or when intent-dependent findings are unconfirmed), `TOP-FIXES.md` with a fix and reference per finding, and `visibility.json`. Exit code makes it a CI gate (#15, #17).
- `site_audit.py --site-url`: dev/preview mode. Production canonicals, links, hreflang and sitemaps map onto `localhost`, and live-only checks are skipped (#14).
- SKILL.md **One-prompt mode** (default deliverable, at most 2 questions, no-tools fallback) and **In a codebase** workflow (find SEO sources, audit a production preview, fix in source, re-run to zero critical/high, offer a CI gate). playbooks.md: "Where SEO lives in the code" for Next.js, Astro, Nuxt, SvelteKit, Remix, Gatsby, Vite SPA and Wix headless/Hydrogen (#16).
- End-to-end suite on a real Astro 5 build with six planted defects (broken must fail and catch all six; fixed must pass), run in CI on every PR (#17).

### Fixed
- Short server-rendered pages are `thin_content` (medium, G6), not misdiagnosed as client-rendered (#17).

## [2.1.2] - 2026-11-29

Failure-mode analysis fixes. Each was reproduced by a test before the fix.

### Fixed
- robots.txt starting with a UTF-8 BOM was parsed as allow-all (#6).
- Prompt-injection guard: SKILL.md treats audited content as data; `possible_prompt_injection` finding (#7).
- New checks: soft 404, canonical-host variants, thin *main* content (#8).
- Bot-scoped robots directives (`googlebot`, `bingbot:`), microdata/RDFa detection, crawl-trap cap (#9).
- UA-only blocks reported as ambiguous (real block or WAF spoof protection) with verification steps (#10).
- Freshness warnings for references unverified for over 120 days, plus a re-verification checklist (#11).
- Dependency major versions pinned; Live audit takes its URL from the input or the `LIVE_AUDIT_URL` variable (#12).

## [2.1.1] - 2026-11-29

Fixes from live testing against a production Wix-headless (Astro) store behind Cloudflare.

### Added
- `.github/workflows/live-audit.yml`: read-only audit of any public site from GitHub's network (bot checks, crawl, rendered comparison, schema), with reports in the job log and as an artifact.

### Fixed
- Rate limiting: `fetch` honours `Retry-After` and backs off on 429/503. `site_audit` slows down, stops after repeated limits and marks the report **INCONCLUSIVE** instead of reporting 429s as page defects. `bot_access` marks results inconclusive when the browser baseline is limited. robots.txt 429 is treated like 5xx (Google behaviour).
- No orphan-page false positives when the crawl stops at `--max-pages`.
- Rendered comparison waits for `load` (not `networkidle`, which never fires with chat widgets) and skips 429 or challenge renders.
- Schema rules now run inside the crawl (one fetch per page). Product `image` is an error when offers exist (merchant listings). No "recommended" noise on nested entities (founder, seller).
- Report groups identical findings across pages (template-level issues). PSI shows a clear hint when the shared quota is exhausted.

## [2.1.0] - 2026-11-29

### Added
- Research-backed reference library (all claims sourced and dated): technical SEO, AI crawlers and robots policies, engines and IndexNow, structured data catalog, keyword research, content answerability, off-site entity, local and international, media, platform mechanics, agent readiness, measurement.
- Gates expanded to G0–G10 with AI-bot access, Bing indexing, raw-HTML retrieval and release integrity.
- Platform playbooks: Wix (verified against the Wix Help Center), Shopify, WordPress, Next.js and other frameworks, static sites.
- Tools: `site_audit.py`, `bot_access.py`, `schema_validate.py`, `generate.py`, `indexnow.py`, `log_analyzer.py`, shared `seo_lib.py` (robots.txt parser with Google's semantics).
- `templates/`: BUSINESS.md, ADR, QUERY-MAP.csv, GATE-REPORT.md, prompt-suite.csv.
- pytest suite (offline fixture site). CI on Python 3.10/3.13. Weekly link check of all cited sources.

### Changed
- `schema_generator.py` rewritten: scriptable, 12 types, never invents values.
- `audit_content.py` is labelled diagnostic-only, no longer installs packages silently, and exits non-zero on failure.
- `SKILL.md` description and workflow broadened to full search + AI visibility.

### Removed
- `platform_preferences.md`, `citation_triggers.md`, `query_patterns.md` (unverified v1 advice, e.g. "Updated [Month Year]" titles and keyword density). Replaced by `platforms.md`, `content-answerability.md` and `keyword-research.md`.

## [2.0.0] - 2026-11-27

### Changed
- Decision-driven workflow, release gates, ADRs, evaluation protocol and playbooks (PR #1).

## [1.0.0] - 2024-02-04

### Added
- Complete chatbot SEO optimization framework
- Content audit script (`audit_content.py`) with 7 quality checks
- Schema markup generator (`schema_generator.py`) supporting Article, FAQ, HowTo, Person schemas
- Comprehensive query patterns reference with 100+ examples
- Citation triggers reference detailing elements that increase citation likelihood
- Platform-specific optimization guides for:
  - ChatGPT Search
  - Google Gemini
  - Perplexity
  - Claude (with search)
- Answer-first content architecture guidelines
- Step-by-step optimization workflow
- Practical examples and before/after comparisons
- Quick reference optimization checklist

### Documentation
- Complete SKILL.md with progressive disclosure structure
- README.md with quick start guide and examples
- CONTRIBUTING.md with development guidelines
- Platform-specific reference guides
- MIT License

### Scripts
- `audit_content.py` - Analyzes content for chatbot-friendliness
  - Checks structure, answer-first formatting, citations, metadata
  - Generates score and actionable recommendations
  - Supports URLs and local files (HTML/Markdown)
- `schema_generator.py` - Creates schema.org markup
  - Interactive CLI for different schema types
  - Outputs ready-to-use JSON-LD
  - Includes examples mode

### Features
- skill.sh compatible packaging
- Zero external dependencies (scripts auto-install if needed)
- Works with URLs or local files
- Progressive disclosure design (lean core, detailed references)

## [0.1.0] - 2024-02-03

### Added
- Initial skill structure
- Basic documentation framework
- Core concept definitions

---

## Version History Summary

- **1.0.0** (2024-02-04) - Initial public release with full feature set
- **0.1.0** (2024-02-03) - Internal development version

## Upcoming Features

Planned for future releases:

### v1.1.0
- [ ] Additional platform support (SearchGPT, others)
- [ ] Extended audit checks (readability scores, mobile optimization)
- [ ] Export audit results to JSON/CSV
- [ ] Batch auditing for multiple URLs

### v1.2.0
- [ ] Integration examples for popular CMS platforms
- [ ] Advanced schema types (Product, Review, Event)
- [ ] Competitor comparison tool
- [ ] Citation tracking dashboard

### v2.0.0
- [ ] Web interface for auditing
- [ ] Real-time content optimization suggestions
- [ ] A/B testing framework
- [ ] API for programmatic access

---

## Migration Guides

### Upgrading from 0.x to 1.0

No breaking changes. Simply replace the old skill file with the new version.

---

## Support

For questions about changes in this release:
- Check [Documentation](README.md)
- Review [Closed Issues](https://github.com/yourusername/chatbot-seo-skill/issues?q=is%3Aissue+is%3Aclosed)
- Ask in [Discussions](https://github.com/yourusername/chatbot-seo-skill/discussions)
