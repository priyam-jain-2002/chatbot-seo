# Contributing

Thanks for helping keep this skill accurate. Search and AI platforms change monthly, so **accuracy beats volume**.

## Evidence standard (required for reference changes)

1. Every factual claim about platform behaviour (bot names, deprecations, limits, controls, reporting) must cite a **primary source**: official docs, an official blog or the vendor's help center. Secondary sources (SEJ, SER, studies) are acceptable for adoption data or news, labelled as such.
2. Update the file's "Verified YYYY-MM-DD" line when you re-check it.
3. Mark anything undocumented as a hypothesis. Don't add "platform preferences" without evidence.
4. No tactics that conflict with spam policies (doorway pages, fake reviews, cloaking, inauthentic mentions).

## Quarterly re-verification

The facts most likely to change. Re-check them against their sources at least every 120 days (CI warns weekly when a file's "Verified" date is older), and update the date:

| Fact | File | Source |
|---|---|---|
| AI/search bot names, roles, robots.txt behaviour | `ai-crawlers.md`, `scripts/seo_lib.py`, `scripts/log_analyzer.py` | OpenAI, Anthropic, Perplexity, Google, Apple, Meta crawler docs |
| Google AI features controls, Search Console AI reporting/toggle | `ai-crawlers.md`, `platforms.md`, `evaluation.md` | Search Central AI features + AI optimization guide |
| Rich-result deprecations (FAQ, HowTo, 2025 phase-outs) | `schema-catalog.md`, `scripts/schema_validate.py`, `scripts/site_audit.py` | Search gallery, Search Central blog |
| Googlebot byte limits, sitemap limits | `technical-seo.md` | Google crawler / sitemap docs |
| Bing AI Performance, IndexNow participants | `engines-and-submission.md` | Bing Webmaster blog, indexnow.org |
| GA4 AI Assistant channel definition | `evaluation.md` | GA4 default channel group help |
| CDN defaults (Cloudflare AI-bot blocking) | `ai-crawlers.md` | Cloudflare docs/changelog |
| Platform behaviour (Wix, Shopify, Next.js) | `playbooks.md` | Vendor help centers |
| Agent protocols (WebMCP, UCP) status | `agent-readiness.md` | Chrome / Google developer docs |

## Code

- Python 3.10+, standard library plus `requests`, `beautifulsoup4` and `lxml`. Optional extras (playwright) must be imported lazily and degrade gracefully.
- Scripts must never install packages, must exit non-zero on failure, must support `--help`, and must only contact URLs the user supplies.
- Add or extend tests in `tests/` using the local fixture site (`tests/conftest.py`). Tests must run offline.
- New bot user agents go in `scripts/seo_lib.py` (`BOTS`) and `scripts/log_analyzer.py` (`BOT_PATTERNS`), each with its source.

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests
```

## Pull requests

Branch from `main`, keep one topic per PR, and describe *what changed and which source supports it*. CI runs the tests and the link checker.

## Reporting issues

Include the URL or page type, the command you ran, its output, and (for platform claims) the source you think is outdated.
