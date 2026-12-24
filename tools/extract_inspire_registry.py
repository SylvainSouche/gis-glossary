#!/usr/bin/env python3
"""
extract_inspire_registry.py - publish the INSPIRE registry names, without definitions.

    python3 tools/extract_inspire_registry.py FOLDER

FOLDER holds the registry's JSON files, one per language, from https://inspire.ec.europa.eu/:
`featureconcept/featureconcept.LANG.json`, `codelist/codelist.LANG.json` and
`codelist/NAME/NAME.LANG.json`, saved with "__" in
place of "/". An entry without a translation falls back to English, so a label identical to the
English one is dropped, as are entries left with English only. Part of the Swedish feature
concept and code list names is Danish: a Swedish name identical to the Danish one is dropped.
Writes published/inspire-registry/inspire_registry.csv.xz and ATTRIBUTION.md.
"""
import csv
import json
import lzma
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "inspire-registry"
LANGUAGES = {r["code"] for r in csv.DictReader(open(ROOT / "registry" / "languages.csv", encoding="utf8"))}
BASE = "http://inspire.ec.europa.eu/"
KINDS = {"featureconcept": "feature concept", "codelist": "code list", "value": "value"}


def clean(node):
    return re.sub(r"\s+", " ", (node.get("text", "") if isinstance(node, dict) else node or "")).strip()


def valid(item):
    identifier = item.get("status", {}).get("id", "") if isinstance(item.get("status"), dict) else ""
    return not identifier or identifier.endswith("/valid")


def main():
    names = defaultdict(dict)  # (kind, id) -> {language: label}
    for path in sorted(Path(sys.argv[1]).glob("*.json")):
        language = path.name.split(".")[-2]
        data = json.loads(path.read_text(encoding="utf8"))
        if language not in LANGUAGES or not data:
            continue
        top = data.get("register") or data["codelist"]
        items = [(KINDS[key], item) for node in top.get("containeditems", []) for key, item in node.items() if key in KINDS]
        if "codelist" in data:
            items.append(("code list", top))
        for kind, item in items:
            label = clean(item.get("label"))
            if label and valid(item):
                names[(kind, item["id"].replace(BASE, ""))][language] = label
    rows, danish = [], 0
    for (kind, identifier), labels in sorted(names.items()):
        english = labels.get("en")
        if not english:
            continue
        kept = {l: t for l, t in labels.items() if l == "en" or t.lower() != english.lower()}
        if kind != "value" and kept.get("sv") and kept["sv"] == kept.get("da"):
            del kept["sv"]
            danish += 1
        if len(kept) > 1:
            rows += [(kind, identifier, language, kept[language]) for language in sorted(kept)]
    OUT.mkdir(parents=True, exist_ok=True)
    with lzma.open(OUT / "inspire_registry.csv.xz", "wt", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["kind", "id", "language", "label"])
        writer.writerows(rows)
    (OUT / "ATTRIBUTION.md").write_text(f"""# INSPIRE registry names

- **Credit:** European Commission, INSPIRE registry
- **Address:** <https://inspire.ec.europa.eu/registry>
- **Licence:** CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>, under the Europa legal
  notice each register cites
- **Retrieved:** 2026-11-28
- **Changes:** names of the feature concepts, code lists and code list values, extracted from the
  registry's JSON files by `tools/extract_inspire_registry.py`. Definitions are not kept. Left
  out: labels identical to the English one (the registry shows English where no translation
  exists), entries with no translation, values that are no longer valid, and {danish} Swedish names
  identical to the Danish one, most of them Danish text filed as Swedish. Ids are relative to
  <{BASE}>.
""", encoding="utf8")
    print(len(rows), "labels;", {k: len({r[1] for r in rows if r[0] == k}) for k in ("feature concept", "code list", "value")},
          "; Swedish dropped", danish)


if __name__ == "__main__":
    main()
