#!/usr/bin/env python3
"""Submit changed URLs via IndexNow (Bing, Yandex, Naver, Seznam, Yep, Amazon...).
Google does not participate.

Protocol: https://www.indexnow.org/documentation
- key: 8-128 chars of [a-zA-Z0-9-], hosted at https://<host>/<key>.txt (or --key-location)
- up to 10,000 URLs per POST; all URLs must belong to --host
- 200 = received, 202 = received/key pending, 400 bad request, 403 key invalid,
  422 URLs/host mismatch, 429 too many requests. "Received" is not "indexed".

Usage:
  python scripts/indexnow.py --new-key
  python scripts/indexnow.py --host www.example.com --key KEY --urls changed.txt [--dry-run]
Only submit URLs that were actually added, meaningfully updated or deleted.
"""
from __future__ import annotations

import argparse
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000
KEY_RE = re.compile(r"^[A-Za-z0-9-]{8,128}$")
MEANING = {200: "received", 202: "received; key validation pending", 400: "bad request (format)",
           403: "key not valid (file missing or content mismatch)", 422: "URLs don't belong to host or key/schema mismatch",
           429: "too many requests - slow down"}


def check_key_file(location: str, key: str) -> tuple[bool, str]:
    try:
        r = requests.get(location, timeout=15, allow_redirects=False)
    except requests.RequestException as e:
        return False, f"cannot fetch key file: {e}"
    if r.status_code != 200:
        return False, f"key file returned {r.status_code} (must be 200 with no redirect)"
    if r.text.strip() != key:
        return False, "key file content does not match the key"
    return True, "key file OK"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new-key", action="store_true", help="Print a new random key and exit")
    ap.add_argument("--host")
    ap.add_argument("--key")
    ap.add_argument("--key-location")
    ap.add_argument("--urls", help="File with one URL per line")
    ap.add_argument("--endpoint", default=ENDPOINT)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.new_key:
        k = secrets.token_hex(16)
        print(k)
        print(f"Host it as /{k}.txt containing exactly: {k}", file=sys.stderr)
        return 0
    if not (a.host and a.key and a.urls):
        ap.error("--host, --key and --urls are required")
    if not KEY_RE.match(a.key):
        ap.error("key must be 8-128 chars of letters, digits or '-'")
    loc = a.key_location or f"https://{a.host}/{a.key}.txt"
    urls = [u.strip() for u in Path(a.urls).read_text().splitlines() if u.strip() and not u.startswith("#")]
    bad = [u for u in urls if (urlparse(u).hostname or "").lower() != a.host.lower()]
    if bad:
        print(f"Refusing: {len(bad)} URLs are not on {a.host} (e.g. {bad[0]})", file=sys.stderr)
        return 2
    urls = list(dict.fromkeys(urls))
    ok, msg = check_key_file(loc, a.key)
    print(msg)
    if not ok and not a.dry_run:
        return 2
    rc = 0
    for i in range(0, len(urls), BATCH):
        batch = urls[i:i + BATCH]
        payload = {"host": a.host, "key": a.key, "keyLocation": loc, "urlList": batch}
        if a.dry_run:
            print(f"[dry-run] would POST {len(batch)} URLs to {a.endpoint}")
            continue
        r = requests.post(a.endpoint, json=payload, headers={"Content-Type": "application/json; charset=utf-8"}, timeout=30)
        print(f"batch {i // BATCH + 1}: {len(batch)} URLs -> HTTP {r.status_code} ({MEANING.get(r.status_code, 'unexpected')})")
        if r.status_code not in (200, 202):
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
