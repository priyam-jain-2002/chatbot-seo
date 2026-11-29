"""FMEA #1: platform facts go stale; the link checker only catches dead links."""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".github" / "scripts"))
import freshness  # noqa: E402


def test_flags_old_and_undated(tmp_path):
    (tmp_path / "old.md").write_text("Verified 2026-01-01.\n")
    (tmp_path / "fresh.md").write_text("Verified against docs on 2026-11-20.\n")
    (tmp_path / "undated.md").write_text("Facts with no date.\n")
    out = dict(freshness.check(tmp_path, today=date(2026, 11, 29), max_age=120, exempt=set()))
    assert "old.md" in out and "undated.md" in out and "fresh.md" not in out


def test_current_references_are_dated_and_fresh_at_release():
    out = freshness.check(ROOT / "references", today=date(2026, 11, 29))
    assert out == [], out


def test_checklist_of_volatile_facts_exists():
    t = (ROOT / "CONTRIBUTING.md").read_text()
    assert "Quarterly re-verification" in t and "ai-crawlers.md" in t
