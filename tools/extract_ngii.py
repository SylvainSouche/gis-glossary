#!/usr/bin/env python3
"""
extract_ngii.py - publish Korean-English pairs of the NGII Spatial Information Glossary.

Keeps only the terms that K-term publishes under KOGL Type 1. Korean wording comes from K-term, the
English from NGII's own list for the same term (K-term shows it on one page per term only).
Usage: extract_ngii.py KTERM_LIST.csv NGII_TERMS.csv
  KTERM_LIST.csv  from tools/fetch_kterm_list.py "공간 정보 용어 사전"
  NGII_TERMS.csv  columns ko and en, from https://www.ngii.go.kr/kor/board/list.do?board_code=dictionary
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "published" / "ngii-glossary" / "ngii_terms.csv"
SPELLING = {
    "coorrection": "correction", "pacel": "parcel", "observion": "observation", "cylinderical": "cylindrical",
    "quantative": "quantitative", "natual": "natural", "classsification": "classification",
    "intermational": "international", "trasfer": "transfer", "intergrated": "integrated",
    "KOMSAT": "KOMPSAT", "multi- purpose satellite, Arirang satellite": "multi-purpose satellite",
    "ETM+ enhanced": "ETM+, enhanced", "FIG, federation internationale des geometres, ": "FIG, ",
    "largescale": "large-scale", "supple- mentary": "supplementary", "earth`s": "earth's"}
ABBREVIATION = re.compile(r"(App\. )?(?=[^ ]*[A-Z].*[A-Z])[A-Za-z0-9/+.\-]{2,9}( ?\d+| code)?")


def key(text):
    return re.sub(r"[\s^·\-‐()（）/]", "", text).lower()


def english_terms(text):
    """Yield (term, type): an abbreviation before its full form, or synonyms."""
    for wrong, right in SPELLING.items():
        text = text.replace(wrong, right)
    text = text.replace("’", "'").replace("＆", "&")
    text = re.sub(r"\s+", " ", re.sub(r"\s*\([^)]*\)\s*", " ", text)).strip()
    head, _, rest = text.partition(", ")
    if rest and ABBREVIATION.fullmatch(head.replace("TCP/ IP", "TCP/IP")):
        return [(re.sub(r"/ ", "/", rest), "term"), (head.replace("/ ", "/"), "abbreviation")]
    return [(part.strip(), "abbreviation" if re.fullmatch(r"[A-Z]{2,}\d*", part.strip()) else "term")
            for part in re.split(r", | / ", text) if part.strip()]


def main():
    pairs = defaultdict(list)
    for row in csv.DictReader(open(sys.argv[2], encoding="utf8")):
        if row["en"].strip():
            for form in {key(row["ko"]), *map(key, re.split(r"[,/;]", row["ko"])), key(re.sub(r"\(.*?\)", "", row["ko"]))}:
                if form and row["en"] not in pairs[form]:
                    pairs[form].append(row["en"])
    rows, missing = [], 0
    for row in csv.DictReader(open(sys.argv[1], encoding="utf8")):
        found = pairs.get(key(row["korean"]))
        if not found and re.fullmatch(r"[A-Za-z][A-Za-z \-]+", row["origin"]):
            found = [row["origin"]]  # a loanword: the original writing is the English term
        missing += not found
        seen = set()
        for text in found or []:
            for term, kind in english_terms(text):
                if len(term) > 1 and term.lower() not in seen:
                    seen.add(term.lower())
                    rows.append((row["id"], row["korean"].replace("^", " "), term, kind))
    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("id", "korean", "english", "english_type"), *rows])
    print(len({r[0] for r in rows}), "terms,", len(rows), "rows,", missing, "without English")


if __name__ == "__main__":
    main()
