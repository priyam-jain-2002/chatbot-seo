# Quick start: your first full visibility audit (about 30 minutes)

```bash
pip install -r requirements.txt
mkdir -p docs/discovery && cp templates/* docs/discovery/
```

## 1. Business context (5 min)
Fill in `docs/discovery/BUSINESS.md`: the entity facts, markets, offers, conversion actions and constraints. Unknowns are fine. Mark them UNKNOWN.

## 2. Crawl and indexability (5–10 min)
```bash
python scripts/site_audit.py https://www.yoursite.com --max-pages 300 --out docs/discovery/audit
```
Open `audit.md`. Fix **critical** and **high** first: noindex on key pages, robots blocks, sitemap errors, client-rendered content, broken canonicals.

For JS-heavy sites, add `--compare-rendered` (needs `pip install playwright && playwright install chromium`). For Core Web Vitals, add `--psi` (set `PSI_API_KEY` for quota).

## 3. AI and search bot access (2 min)
```bash
python scripts/bot_access.py https://www.yoursite.com/ https://www.yoursite.com/<top-product-or-service>
```
Every *search* and *user-fetch* bot should get the same content as the browser. If one is blocked or challenged, check robots.txt and your CDN/WAF bot settings (`references/ai-crawlers.md` §3). Then pick a crawler policy and generate robots.txt:
```bash
python scripts/generate.py robots --policy max-visibility --sitemap https://www.yoursite.com/sitemap.xml
```
Record the choice as ADR-001 (`templates/ADR-template.md`).

## 4. Structured data (3 min)
```bash
python scripts/schema_validate.py https://www.yoursite.com/ https://www.yoursite.com/<product>
python scripts/schema_generator.py --example organization   # starting input
```

## 5. Engines and measurement (10 min, in dashboards)
- Search Console: Domain property, submit the sitemap, check Page indexing.
- Bing Webmaster Tools: import from Search Console, submit the sitemap, check **AI Performance**. Turn on IndexNow (built into many platforms, otherwise `scripts/indexnow.py`).
- GA4: check the **AI Assistant** channel, then add the custom AI regex channel group (`references/evaluation.md` §3).
- If you have logs: `python scripts/log_analyzer.py access.log.gz --verify-dns`.

## 6. Answerability and AI prompts (5 min to set up)
- List 10–20 priority queries in `QUERY-MAP.csv`, each with one canonical URL and the facts it must state.
- Put 20 prompts in `prompt-suite.csv` and run each 3× on the assistants you care about. That's your baseline.

## 7. Score the gates
Fill in `GATE-REPORT.md` (G0–G10, `references/gates.md`). Critical blockers go first. Everything else gets an owner and a date.

Then follow the playbook for your business and platform in `references/playbooks.md`.
