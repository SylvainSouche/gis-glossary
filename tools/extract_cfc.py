#!/usr/bin/env python3
"""
extract_cfc.py - publish the French cartography definitions the Comité français de cartographie gave Wiktionary.

    python3 tools/extract_cfc.py fetch PAGES.json     # read the pages that credit the CFC (about 1 MB)
    python3 tools/extract_cfc.py PAGES.json           # write published/cfc-glossaire/

Only definitions labelled "cartographie" are kept, on pages that carry the credit Modèle:Import:CFC. Volunteers
reviewed and formatted them, so the credit is to both. Translations on the pages are not taken.
"""
import csv
import gzip
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://fr.wiktionary.org/w/api.php?"
QUERY = {"action": "query", "generator": "embeddedin", "geititle": "Modèle:Import:CFC", "geilimit": "50",
         "geinamespace": "0", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
         "format": "json", "formatversion": "2", "maxlag": "5"}


def fetch(path):
    pages, more = {}, {}
    while True:
        request = urllib.request.Request(API + urllib.parse.urlencode({**QUERY, **more}), headers={
            "User-Agent": "gis-glossary-extract/1.0", "Accept-Encoding": "gzip"})
        for attempt in range(8):
            try:
                body = urllib.request.urlopen(request, timeout=30).read()
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 7:
                    raise
                time.sleep(int(error.headers.get("Retry-After") or 20 * (attempt + 1)))
        data = json.loads(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)
        for page in data.get("query", {}).get("pages", []):
            if page.get("revisions"):
                revision = page["revisions"][0]
                pages[page["title"]] = {"rev": revision["revid"], "text": revision["slots"]["main"]["content"]}
        if "continue" not in data:
            break
        more = data["continue"]
        time.sleep(4)
    Path(path).write_text(json.dumps(pages, ensure_ascii=False), encoding="utf8")
    print(len(pages), "pages")


def plain(text):
    """Wikitext to plain text: link labels and the few templates that carry words."""
    text = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", text)
    text = re.sub(r"\[\[(?:[^]|]*\|)?([^]]*)\]\]", r"\1", text)
    text = re.sub(r"\{\{(?:term|terme|lien|lien-ancre-étym|w|nom w pc|variante de)\|([^{}|]*)[^{}]*\}\}",
                  lambda m: f"({m[1]})" if m[0].startswith("{{term") else m[1], text)
    text = re.sub(r"\{\{(?:unité|nb|nombre)\|([^{}|]*)\|?([^{}|]*)[^{}]*\}\}", r"\1 \2", text)
    left = re.findall(r"\{\{([^{}|]*)", text)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>|'{2,}", "", text))).strip(), left


def main():
    if sys.argv[1] == "fetch":
        return fetch(sys.argv[2])
    pages = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
    rows, dropped, templates = [], [], set()
    for title, page in sorted(pages.items()):
        french = re.search(r"(?ms)^==\s*\{\{langue\|fr\}\}\s*==(.*?)(?=^==\s*\{\{langue\||\Z)", page["text"])
        found = 0
        for line in re.findall(r"(?m)^#(?![*:#])\s*(.+)", french[1] if french else ""):
            if re.search(r"\{\{lexique\|[^}]*cartographie", line):
                definition, left = plain(line)
                templates |= set(left) - {"lexique"}
                if definition:
                    found += 1
                    rows.append([f"{title}#{found}", title, definition,
                                 f"https://fr.wiktionary.org/w/index.php?oldid={page['rev']}"])
        if not found:
            dropped.append(title)
    with open(ROOT / "published/cfc-glossaire/cfc_definitions.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["key", "fr", "definition", "source_address"])
        writer.writerows(rows)
    print(len(rows), "definitions,", len(pages) - len(dropped), "terms;", len(dropped), "pages without one")
    print("templates removed:", sorted(templates))


if __name__ == "__main__":
    main()
