#!/usr/bin/env python3
"""
fetch_ekilex.py - download one termbase of Ekilex, the database behind Sõnaveeb (CC BY 4.0), into cache/ekilex/.

    python3 tools/fetch_ekilex.py geoinf

It needs a free Ekilex API key (https://ekilex.ee, user profile), stored once in the macOS keychain:
    security add-generic-password -a ekilex -s ekilex-api -w
On another system, put it in the variable EKILEX_KEY. The key is never printed or written to a file.
"""
import http.client
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
API = urlsplit(os.environ.get("EKILEX_API", "https://ekilex.ee/api"))
LOCAL = threading.local()


def key():
    return os.environ.get("EKILEX_KEY") or subprocess.run(
        ["security", "find-generic-password", "-s", "ekilex-api", "-w"],
        capture_output=True, text=True, check=True).stdout.strip()


def get(path, secret):
    """Fetch one path over the thread's open connection; after a network error, reconnect and try again."""
    for attempt in range(5):
        try:
            if not getattr(LOCAL, "connection", None):
                kind = http.client.HTTPSConnection if API.scheme == "https" else http.client.HTTPConnection
                LOCAL.connection = kind(API.netloc, timeout=15)
            LOCAL.connection.request("GET", f"{API.path}/{quote(path, safe='/*')}", headers={"ekilex-api-key": secret})
            response = LOCAL.connection.getresponse()
            body = response.read()
        except (OSError, http.client.HTTPException):
            LOCAL.connection = None
            time.sleep(2 ** attempt)
            continue
        if response.status != 200:
            sys.exit(f"{path}: HTTP {response.status}")
        return json.loads(body)
    sys.exit(f"{path}: no answer after 5 attempts")


def main():
    dataset, secret = sys.argv[1], key()
    words = get(f"public_word/{dataset}", secret)
    # A search for "*" alone fails, so search by first letter.
    letters = sorted({w["value"][0].lower() for w in words})
    with ThreadPoolExecutor(4) as pool:
        concepts = {}
        for found in pool.map(lambda c: get(f"meaning/search/{c}*/{dataset}", secret), letters):
            concepts.update({m["meaningId"]: m for m in found["results"] or []})
        missing = {w["wordId"] for w in words} - {w["wordId"] for m in concepts.values() for w in m["meaningWords"]}
        if missing:
            sys.exit(f"{len(missing)} words belong to no concept found: {sorted(missing)[:10]}")
        details = pool.map(lambda i: get(f"meaning/details/{i}/{dataset}", secret), sorted(concepts))
        meanings = [concepts[d["meaningId"]] | {"details": d} for d in details]
    out = ROOT / "cache" / "ekilex" / f"{dataset}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"words": words, "meanings": meanings}, ensure_ascii=False), "utf8")
    print(len(words), "words,", len(meanings), "concepts ->", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
