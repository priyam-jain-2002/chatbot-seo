#!/usr/bin/env python3
"""End-to-end: build a real Astro site, serve the production preview, run the skill's one command in dev mode.

  python tests/e2e/run_e2e.py --state broken   # must FAIL, catching all six planted defects
  python tests/e2e/run_e2e.py --state fixed    # must PASS: no critical/high, automated gates PASS
"""
import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SITE = "https://www.example-shop.test"
EXPECT_BROKEN = {"no_sitemap_urls", "robots_blocks_bot", "schema_error", "duplicate_title", "noindex", "thin_raw_html"}


def port_in_use(port):
    with socket.socket() as sk:
        return sk.connect_ex(("127.0.0.1", port)) == 0


def wait_up(url, secs=60):
    for _ in range(secs * 2):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit(f"preview never came up at {url}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", choices=["broken", "fixed"], required=True)
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp()) / "site"
    src = HERE / "astro-shop"
    skip = {"dist", ".astro", "node_modules"}
    shutil.copytree(src, work, ignore=lambda d, names: [n for n in names if Path(d) == src and n in skip])
    if (src / "node_modules").exists():
        (work / "node_modules").symlink_to(src / "node_modules")
    if a.state == "broken":
        sys.path.insert(0, str(HERE))
        from break_site import break_site
        break_site(work)
    if not (work / "node_modules").exists():
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=work, check=True)
    subprocess.run(["npx", "astro", "build"], cwd=work, check=True, stdout=subprocess.DEVNULL)
    if port_in_use(4321):
        raise SystemExit("port 4321 already in use - refusing to audit a stale server")
    prev = subprocess.Popen(["npx", "astro", "preview", "--port", "4321", "--host", "127.0.0.1"], cwd=work,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        wait_up("http://127.0.0.1:4321/")
        out = work / "report"
        rc = subprocess.run([sys.executable, str(ROOT / "scripts" / "visibility_check.py"), "http://127.0.0.1:4321/",
                             "--site-url", SITE, "--out", str(out), "--delay", "0", "--fail-on", "high"]).returncode
    finally:
        os.killpg(prev.pid, signal.SIGTERM)  # npx spawns the server as a child; stop the whole group
        prev.wait(timeout=20)
        for _ in range(40):
            if not port_in_use(4321):
                break
            time.sleep(0.25)
    data = json.loads((out / "visibility.json").read_text())
    rep = json.loads((out / "site_audit.json").read_text())
    codes = {i["code"] for i in rep["issues"]}
    gates = {k: v["status"] for k, v in data["gates"].items()}
    print(json.dumps({"state": a.state, "exit": rc, "codes": sorted(codes), "gates": gates}, indent=1))
    if a.state == "broken":
        missing = EXPECT_BROKEN - codes
        assert rc == 1, "broken site must fail --fail-on high"
        assert not missing, f"planted defects not detected: {missing}"
        assert all(gates[g] == "FAIL" for g in ("G1", "G2", "G5")), gates
        assert gates["G3"] != "PASS", "a stray noindex must not let G3 pass"
        unhinted = [f["code"] for f in data["top_fixes"] if f["fix"] == "See the finding detail"]
        assert not unhinted, f"top fixes without a fix hint: {unhinted}"
    else:
        high = [i for i in rep["issues"] if i["severity"] in ("critical", "high")]
        assert rc == 0 and not high, high
        assert all(gates[g] == "PASS" for g in ("G1", "G2", "G3", "G5")), gates
        assert rep["sitemap_urls"] >= 5 and rep["pages_crawled"] >= 6
    print(f"E2E {a.state}: PASS")


if __name__ == "__main__":
    main()
