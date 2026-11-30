# Installation

## As an agent skill

The skill is the folder containing `SKILL.md` (plus `references/`, `scripts/` and `templates/`).

Install it in a project with the skills CLI:

```bash
npx skills add priyam-jain-2002/chatbot-seo --skill chatbot-seo
```

- **Claude Code / Claude Agent SDK:** clone it into your skills directory, for example `~/.claude/skills/chatbot-seo/` (personal) or `.claude/skills/chatbot-seo/` (project). It's picked up automatically from the `SKILL.md` frontmatter.
- **Claude apps:** zip the folder (or use the `.skill` asset from a GitHub Release) and upload it in the Skills settings.
- **Other agents (Codex, Cursor, etc.):** point the agent at `SKILL.md` as an instruction file. It's plain Markdown with progressive disclosure into `references/`.

```bash
git clone https://github.com/priyam-jain-2002/chatbot-seo.git ~/.claude/skills/chatbot-seo
```

## Tools

```bash
cd chatbot-seo
python -m venv .venv && . .venv/bin/activate     # optional
pip install -r requirements.txt                   # requests, beautifulsoup4, lxml
pip install playwright && playwright install chromium   # optional: rendered comparison
```

Python 3.10+. The scripts never install packages themselves and only contact the URLs you give them (plus PageSpeed Insights when you pass `--psi`).

## Verify

```bash
pip install -r requirements-dev.txt
python test.py        # runs the pytest suite against a local fixture site
```
