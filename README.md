# Chatbot SEO for technical SEO and AI search audits

Audit how a site appears in traditional search and how AI search tools can find and cite it. Use it during site launches and migrations, to diagnose indexing or AI crawler access, or to produce a prioritized fix list.

It covers technical SEO (crawling, indexing, meta tags, canonicals, robots.txt, sitemaps, rendering, Core Web Vitals), GEO/AEO (AI-crawler access, answerability, entity signals), structured data, keyword research, local and international SEO, off-site footprint, Bing/IndexNow, agent readiness and AI-referral measurement. Every reference cites official documentation and is dated, and a weekly CI job checks all cited links.

[Skill guide](https://priyamjain.me/skills/chatbot-seo/) · [skills.sh listing](https://www.skills.sh/priyam-jain-2002/chatbot-seo/chatbot-seo)

## Install as an agent skill

```bash
npx skills add priyam-jain-2002/chatbot-seo --skill chatbot-seo
```

Try “Audit this site for indexing and AI search visibility. Show me the evidence and the three fixes to do first.” The audit scripts require Python 3.10+ and the dependencies below.

## How it works

`SKILL.md` is the entry point for an agent. It runs a workflow (context → baseline audit → gates G0–G10 → decisions → implement → verify in production → report) and loads only the reference file each task needs.

```
Discoverability → Retrievability → Answerability → Trust → Actionability → Measurement
```

## Quick start

```bash
git clone https://github.com/priyam-jain-2002/chatbot-seo.git && cd chatbot-seo
pip install -r requirements.txt          # Python 3.10+

python scripts/visibility_check.py https://www.example.com/            # one command: gate report + top fixes
python scripts/visibility_check.py http://localhost:4321/ --site-url https://www.example.com   # your local preview build
python scripts/site_audit.py https://www.example.com --max-pages 200 --out audit
python scripts/bot_access.py https://www.example.com/ https://www.example.com/key-product
python scripts/schema_validate.py https://www.example.com/key-product
python scripts/generate.py robots --policy visible-no-training --sitemap https://www.example.com/sitemap.xml
python scripts/log_analyzer.py access.log.gz --verify-dns
```

See [QUICKSTART.md](QUICKSTART.md) for a first full audit and [INSTALL.md](INSTALL.md) for installing it as a skill.

## Tools

| Script | Purpose |
|---|---|
| `visibility_check.py` | **Start here.** Runs everything, writes `GATE-REPORT.md` + `TOP-FIXES.md`. `--site-url` for local previews. CI-ready exit code. |
| `site_audit.py` | Crawl and audit indexability, canonicals, sitemaps, hreflang, orphans, duplicates, JSON-LD, raw-HTML content, robots per bot. Optional rendered-vs-raw and Core Web Vitals. |
| `bot_access.py` | Fetch pages as 14 search/AI bots vs a browser. Catches robots blocks, WAF challenges and missing content. |
| `schema_validate.py` | JSON-LD vs Google requirements, value formats, visible-text match, deprecated types |
| `generate.py` | robots.txt policies, sitemap/sitemap index, `<head>` meta, llms.txt |
| `schema_generator.py` | JSON-LD for 12 types from JSON input |
| `indexnow.py` | IndexNow submission (Bing, Yandex, Naver, …) |
| `log_analyzer.py` | Server/CDN logs: bot activity, errors, spoofing, AI referrals |
| `audit_content.py` | Single-page content heuristics (diagnostic only) |

**No network access locally?** Run *Actions → Live audit → Run workflow* with your URL. It audits from GitHub's network, read-only and with polite delays.

## Reference library

`references/`: gates, technical-seo, ai-crawlers, engines-and-submission, schema-catalog, keyword-research, content-answerability, offsite-entity, local-international, media, platforms, agent-readiness, playbooks (business types plus Wix / Shopify / WordPress / Next.js), decision-system, evaluation.

`templates/`: BUSINESS.md, ADR, QUERY-MAP.csv, GATE-REPORT.md and prompt-suite.csv to copy into your project.

## What this skill will not do

It won't promise rankings, citations or revenue. It doesn't recommend doorway pages, fake reviews, inauthentic mentions, cloaking or keyword stuffing. It treats llms.txt and "AI-only" files as optional, because Google says Search ignores them. It keeps platform "preferences" as hypotheses unless they're documented.

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests        # offline fixture site; no network needed
python tests/e2e/run_e2e.py --state broken && python tests/e2e/run_e2e.py --state fixed   # real Astro build (needs Node 22)
```

## License

MIT — see [LICENSE](LICENSE).
