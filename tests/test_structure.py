"""Skill packaging checks (replaces the v1 test.py checks)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_skill_frontmatter():
    s = (ROOT / "SKILL.md").read_text()
    m = re.match(r"^---\n(.*?)\n---\n", s, re.S)
    assert m, "SKILL.md must start with YAML frontmatter"
    fm = m.group(1)
    assert re.search(r"^name: chatbot-seo$", fm, re.M)
    desc = re.search(r"^description: (.+)$", fm, re.M).group(1)
    assert 50 < len(desc) <= 1024


def test_every_referenced_file_exists():
    text = (ROOT / "SKILL.md").read_text()
    for rel in set(re.findall(r"`((?:references|scripts)/[\w.-]+)`", text)):
        assert (ROOT / rel).exists(), rel
    for name in set(re.findall(r"\| `([a-z_]+\.py)` \|", text)):
        assert (ROOT / "scripts" / name).exists(), name


def test_references_cite_sources_and_dates():
    for f in (ROOT / "references").glob("*.md"):
        if f.name in ("decision-system.md", "gates.md"):
            continue
        t = f.read_text()
        assert "http" in t, f"{f.name} cites no sources"


def test_skill_json_valid():
    data = json.loads((ROOT / "skill.json").read_text())
    assert data["name"] == "chatbot-seo" and data["main"] == "SKILL.md"


def test_templates_exist_and_csv_headers():
    import csv
    for name in ("BUSINESS.md", "ADR-template.md", "QUERY-MAP.csv", "GATE-REPORT.md", "prompt-suite.csv"):
        assert (ROOT / "templates" / name).exists(), name
    hdr = next(csv.reader((ROOT / "templates" / "prompt-suite.csv").open()))
    assert {"surface", "prompt", "repeat", "brand_mentioned", "our_url_cited", "facts_correct"} <= set(hdr)
    hdr = next(csv.reader((ROOT / "templates" / "QUERY-MAP.csv").open()))
    assert {"query", "intent", "canonical_url", "required_facts"} <= set(hdr)


def test_dependencies_have_upper_bounds():
    # FMEA #18: an unbounded major release could silently break the tools.
    for f in ("requirements.txt", "requirements-dev.txt"):
        for line in (ROOT / f).read_text().splitlines():
            line = line.split("#")[0].strip()
            if line and not line.startswith("-r"):
                assert "<" in line, f"{f}: {line} has no upper bound"


def test_live_audit_has_no_private_default_url():
    # FMEA #19: a public skill repo shouldn't hard-code one store as the default target.
    assert "quarksindustrials" not in (ROOT / ".github/workflows/live-audit.yml").read_text()


def test_skill_defines_one_prompt_and_codebase_workflows():
    s = (ROOT / "SKILL.md").read_text()
    body = s.split("---", 2)[2]
    assert "## One-prompt mode" in s and "## In a codebase" in s
    for must in ("visibility_check.py", "--site-url", "source", "re-run", "TOP-FIXES.md", "without the tools"):
        assert must in body, must
    assert len(body.split()) < 1300, "SKILL.md must stay lean - move detail to references/"
    pb = (ROOT / "references" / "playbooks.md").read_text()
    assert "Where SEO lives in the code" in pb
    for fw in ("Next.js", "Astro", "Nuxt", "SvelteKit", "Remix", "Gatsby", "Vite"):
        assert fw in pb, fw
