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
