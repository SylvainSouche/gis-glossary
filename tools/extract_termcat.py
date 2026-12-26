#!/usr/bin/env python3
"""
extract_termcat.py - publish TERMCAT's physical geography and meteorology terms.

    python3 tools/extract_termcat.py TERMCAT_TERMS.csv

The input is one row per term of TERMCAT's HTML edition (CC BY 3.0), read in the scrapping-gis project
(handoff-gis-glossary/2026-12-26-termcat-geography-meteorology). The XML edition is CC BY-ND and is not used.
Bracketed marks after a term, such as [US] or the origin of a loanword [de], move to the note. Symbols (Cb) are
left out. Writes published/termcat/termcat_terms.csv.xz.
"""
import csv
import lzma
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DICTIONARY = {"Geografia física": "geografia-fisica", "Meteorologia": "meteorologia"}
MARK = re.compile(r"\s*\[([^\]]+)\]$")
KIND = {"terme pral.": "preferred", "sin. compl.": "admitted", "sigla": "abbreviation", "abrev.": "abbreviation"}


def main():
    out = []
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["language"] == "sbl":
                continue
            mark = MARK.search(row["term"])
            term = MARK.sub("", row["term"]).strip()
            kind = KIND.get(row["term_rank"], "unknown")
            if kind == "unknown" and re.fullmatch("[A-Z]{1,5}", term):
                kind = "abbreviation"
            note = "; ".join(filter(None, [row["note"], mark and mark[1]]))
            out.append([f"{DICTIONARY[row['dictionary']]}/{row['entry']}", row["subject"], row["language"],
                        term, kind, note])
    with lzma.open(ROOT / "published/termcat/termcat_terms.csv.xz", "wt", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "subject", "language", "term", "kind", "note"])
        writer.writerows(out)
    print(len(out), "terms")


if __name__ == "__main__":
    main()
