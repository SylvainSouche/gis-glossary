#!/usr/bin/env python3
"""
extract_geoera.py - publish the GeoERA Keyword Thesaurus (European Geological Data Infrastructure).

    python3 tools/extract_geoera.py KEYWORD.ttl

KEYWORD.ttl is the Turtle file served at https://data.geoscience.earth/ncl/geoera/keyword for
"Accept: text/turtle" (2.8 MB). Writes to published/geoera-keywords/:

    geoera_labels.csv.xz   id, language, label, status (preferred, alternative)
    geoera_concepts.csv    id, label, categories, matches (addresses of close matches; " | " between values)

Labels are unchanged except for stray spaces, zero-width characters and final full stops.
"""
import csv
import io
import lzma
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "published" / "geoera-keywords"
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"@([a-zA-Z-]+)')
PROPERTY = re.compile(r'\n\s+(\w+:\w+)\s+((?:"(?:[^"\\]|\\.)*"(?:@[\w-]+)?|<[^>]*>|[^";<])*?)\s*(?:;|\Z)')
STATUS = {"skos:prefLabel": "preferred", "skos:altLabel": "alternative"}


def clean(text):
    text = re.sub(r"[\u200b-\u200d\ufeff]", "", text.replace('\\"', '"'))
    return re.sub(r"(?<!\.)\.$", "", re.sub(r"\s+", " ", text).strip())


def main():
    turtle = Path(sys.argv[1]).read_text(encoding="utf8")
    labels, concepts = [], []
    for block in re.split(r"\.\s*\n\s*\n", turtle):
        if "skos:prefLabel" not in block:
            continue
        key = int(re.search(r"<https://data\.geoscience\.earth/ncl/geoera/keyword/(\d+)>", block)[1])
        properties = dict(PROPERTY.findall(block))
        rows = {(key, language, clean(text), status) for name, status in STATUS.items()
                for text, language in LITERAL.findall(properties.get(name, ""))}
        labels += rows
        concepts.append((key, next(row[2] for row in rows if row[1] == "en" and row[3] == "preferred"),
                         " | ".join(sorted(text for text, _ in LITERAL.findall(properties.get("dbo:category", "")))),
                         " | ".join(sorted(re.findall(r"<([^>]+)>", properties.get("skos:closeMatch", ""))))))
    OUT.mkdir(parents=True, exist_ok=True)
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(("id", "language", "label", "status"))
    writer.writerows(sorted(labels, key=lambda row: (row[0], row[1], row[3] != "preferred", row[2])))
    (OUT / "geoera_labels.csv.xz").write_bytes(lzma.compress(text.getvalue().encode("utf8"), preset=9))
    with open(OUT / "geoera_concepts.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("id", "label", "categories", "matches"))
        writer.writerows(sorted(concepts))
    print(f"{len(concepts)} concepts, {len(labels)} labels, {len({row[1] for row in labels})} languages")


if __name__ == "__main__":
    main()
