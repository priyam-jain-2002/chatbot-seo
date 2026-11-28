# Repository structure

```
chatbot-seo/
├── SKILL.md                      # Agent entry point: workflow, rules, reference map, tools
├── references/                   # Loaded on demand (progressive disclosure)
│   ├── gates.md                  # G0–G10 release/audit gates + critical blockers
│   ├── technical-seo.md          # crawl/index, status codes, <head>, robots.txt, sitemaps, JS, CWV
│   ├── ai-crawlers.md            # AI/search bot matrix, robots policies, CDN/WAF traps, llms.txt
│   ├── engines-and-submission.md # Search Console, Bing WMT, IndexNow, "not indexed" diagnosis
│   ├── schema-catalog.md         # structured data types, templates, deprecations
│   ├── keyword-research.md       # query research, clustering, query fan-out
│   ├── content-answerability.md  # non-commodity content, extractable facts, E-E-A-T
│   ├── offsite-entity.md         # entity, profiles, reviews, digital PR
│   ├── local-international.md    # local SEO, hreflang, international structure
│   ├── media.md                  # image and video SEO
│   ├── platforms.md              # how each AI/search surface retrieves + how to measure
│   ├── agent-readiness.md        # semantic HTML for agents, WebMCP, UCP
│   ├── playbooks.md              # business + platform (Wix, Shopify, WordPress, Next.js) playbooks
│   ├── decision-system.md        # ADRs and durable project files
│   └── evaluation.md             # GSC/Bing/GA4/logs measurement, AI prompt suite
├── scripts/
│   ├── seo_lib.py                # shared: robots parser, fetcher, HTML/JSON-LD/sitemap extraction, bot UAs
│   ├── site_audit.py · bot_access.py · schema_validate.py · generate.py
│   ├── schema_generator.py · indexnow.py · log_analyzer.py · audit_content.py
├── templates/                    # BUSINESS.md, ADR, QUERY-MAP.csv, GATE-REPORT.md, prompt-suite.csv
├── tests/                        # pytest suite + local fixture site (offline)
├── examples/                     # sample pages for audit_content.py
└── .github/workflows/            # tests (py3.10/3.13), weekly source-link check, release packaging
```

Each reference ends with a **Sources** section and a verification date. `links.yml` checks every cited URL weekly.
