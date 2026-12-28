#!/usr/bin/env python3
"""
extract_landslides_no.py - publish the Norwegian landslide terms of Bondevik & Rüther (2025).

    python3 tools/extract_landslides_no.py LANDSLIDE_TERMS.csv

The input was read from the article in the scrapping-gis project
(handoff-gis-glossary/2026-12-28-landslide-terms-norwegian). The column status is the glossary's:
- proposed: a term the authors propose, not settled usage;
- search: an older word the article calls ambiguous (flaumskred is both debris flow and debris flood);
  kept to find texts that use it, never given as the translation;
- unused: the coarse subtype of debris flood, whose English name is that of the wider concept.
Definitions are not kept.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def status(row):
    if row["concept"] == "8":
        return "unused"
    text = row["status"]
    if text.startswith("older term"):
        return "search"
    if text.startswith("proposed"):
        return "proposed"
    return "admitted" if "synonym" in text else "unknown" if "text only" in text else "preferred"


def main():
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(ROOT / "published/landslide-terms-no/landslide_terms.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["concept", "number_in_article", "language", "term", "status", "status_in_article"])
        for row in rows:
            writer.writerow([row["concept"], row["number_in_article"], row["language"], row["term"],
                             status(row), row["status"]])
    print(len(rows), "terms")


if __name__ == "__main__":
    main()
