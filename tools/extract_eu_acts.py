#!/usr/bin/env python3
"""
extract_eu_acts.py - publish the Maltese and Irish terms of seven EU acts on geodata and space.

    python3 tools/extract_eu_acts.py EU_ACTS_TERMS.csv

The input pairs the terms of the Maltese, Irish and English versions of each act; it was made in the
scrapping-gis project (handoff-gis-glossary/2026-12-26-eu-acts-mt-ga). Two files are written:
- published/inspire-regulation/inspire_reg_mt.csv: INSPIRE names, keyed by technical name;
- published/eu-acts/eu_acts_terms.csv: the other terms. The column left_out gives the reason why a term
  is not loaded, after reading its definition against the glossary concept with the same English name.
Definitions are not kept.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SENSE = "defined in another sense than the glossary concept"
NARROW = "defined for this act only"
FORM = "verb or noun form does not match the English"
LEFT_OUT = {
    **dict.fromkeys(["style", "type", "end point", "access point", "legend", "situation", "amalgamation"], SENSE),
    **dict.fromkeys(["performance", "capacity", "availability", "public undertaking", "re-use"], NARROW),
    **dict.fromkeys(["instantiate", "publish", "collect", "report", "manage", "restrict", "regulate"], FORM),
}


def lower_first(text):
    """Headings write Lingwa Naturali; keep names (Copernicus) and abbreviations (GOVSATCOM)."""
    return text if text[1:2].isupper() or text.startswith("Copernicus") else text[0].lower() + text[1:]


def main():
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(ROOT / "published/inspire-regulation/inspire_reg_en.csv", encoding="utf8", newline="") as f:
        english = {row["key"]: row for row in csv.DictReader(f)}
    names = [row for row in rows if row["key"].startswith("code:")]
    with open(ROOT / "published/inspire-regulation/inspire_reg_mt.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["key", "language", "label", "section", "act"])
        for row in names:
            key = row["key"][5:]
            writer.writerow([key, row["language"], row["term"], english[key]["section"], row["act"]])
    with open(ROOT / "published/eu-acts/eu_acts_terms.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["act", "key", "language", "term", "english", "left_out"])
        for row in rows:
            if not row["key"].startswith("code:"):
                heading = row["act"].startswith("02009R0976") or row["term_en"] in ("Agriculture", "Aquaculture")
                term, term_en = (lower_first(row[c]) if heading else row[c] for c in ("term", "term_en"))
                writer.writerow([row["act"], row["key"], row["language"], term, term_en,
                                 LEFT_OUT.get(term_en.lower(), "")])
    print(len(names), "INSPIRE names;", len(rows) - len(names), "other terms")


if __name__ == "__main__":
    main()
