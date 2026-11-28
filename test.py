#!/usr/bin/env python3
"""Run the test suite (kept for backward compatibility: `python test.py`)."""
import subprocess
import sys

sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"]))
