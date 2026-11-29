#!/usr/bin/env python3
"""Warn when a reference's "Verified YYYY-MM-DD" date is older than MAX_AGE days (or missing).
Platform facts (bot names, deprecations, limits) change; see CONTRIBUTING.md "Quarterly re-verification".
Prints GitHub ::warning:: annotations; never fails the build."""
import re
import sys
from datetime import date
from pathlib import Path

MAX_AGE = 120
EXEMPT = {"gates.md", "decision-system.md"}  # process docs, no platform facts
DATE_RE = re.compile(r"[Vv]erified[^\n]*?(\d{4}-\d{2}-\d{2})")


def check(folder, today=None, max_age=MAX_AGE, exempt=EXEMPT):
    today = today or date.today()
    out = []
    for f in sorted(Path(folder).glob("*.md")):
        if f.name in exempt:
            continue
        dates = [date.fromisoformat(d) for d in DATE_RE.findall(f.read_text(encoding="utf-8"))]
        if not dates:
            out.append((f.name, "no 'Verified YYYY-MM-DD' line"))
        elif (today - min(dates)).days > max_age:
            out.append((f.name, f"last verified {min(dates)} ({(today - min(dates)).days} days ago)"))
    return out


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "references"
    for name, why in check(folder):
        print(f"::warning file=references/{name}::Re-verify platform facts: {why}")
