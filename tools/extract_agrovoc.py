#!/usr/bin/env python3
"""
extract_agrovoc.py - publish AGROVOC labels for the target languages.

    python3 tools/extract_agrovoc.py PATH/TO/agrovoc_core.nt.zip

AGROVOC is the multilingual thesaurus of the FAO (agriculture, food, environment). Download the
core release from https://agrovoc.fao.org/latestAgrovoc/agrovoc_core.nt.zip (75 MB). Keeps the
preferred and alternative labels of concepts that have an English preferred label. Leaves out
taxa (concepts with a taxonomic rank), the Chemicals subvocabulary, replaced concepts, acronyms,
definitions and notes. The loader only attaches these concepts to ones other sources start, so
farming vocabulary outside the glossary's scope never enters it.
Writes published/agrovoc/agrovoc_labels.csv.xz and ATTRIBUTION.md.
"""
import csv
import io
import lzma
import re
import sys
import zipfile
from pathlib import Path

from chinese import chinese_code

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "agrovoc"
LANGUAGES = {r["code"] for r in csv.DictReader(open(ROOT / "registry" / "languages.csv", encoding="utf8"))} | {"zh"}
BASE = "<http://aims.fao.org/aos/agrovoc/"
TRIPLE = re.compile(r'^(\S+) <([^>]+)> (.+) \.$')
LITERAL = re.compile(r'^"((?:[^"\\]|\\.)*)"(?:@([A-Za-z-]+))?')
ESCAPE = re.compile(r'\\(?:u([0-9A-Fa-f]{4})|U([0-9A-Fa-f]{8})|(.))')
HUNGARIAN = str.maketrans("õûÕÛ", "őűŐŰ")  # letters Hungarian does not have, from an old encoding error
PLAIN = {"n": " ", "r": " ", "t": " "}


def unescape(text):
    text = ESCAPE.sub(lambda m: chr(int(m[1] or m[2], 16)) if m[1] or m[2] else PLAIN.get(m[3], m[3]), text)
    return re.sub(r"\s+", " ", text).strip()


def main():
    labels, links, dropped, acronyms = {}, [], set(), set()
    with zipfile.ZipFile(sys.argv[1]) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".nt"))
        issued = "%d-%02d-%02d" % archive.getinfo(name).date_time[:3]
        for line in io.TextIOWrapper(archive.open(name), encoding="utf8"):
            match = TRIPLE.match(line)
            if not match:
                continue
            subject, predicate, value = match.groups()
            predicate = re.split(r"[#/]", predicate)[-1]
            if predicate == "literalForm":
                literal = LITERAL.match(value)
                if literal and literal[2] in LANGUAGES:
                    text = unescape(literal[1])
                    labels[subject] = (literal[2], text.translate(HUNGARIAN) if literal[2] == "hu" else text)
            elif predicate in ("prefLabel", "altLabel"):
                links.append((subject, value, "preferred" if predicate == "prefLabel" else "admitted"))
            elif predicate in ("hasTaxonomicRank", "isReplacedBy"):
                dropped.add(subject)
            elif predicate == "isPartOfSubvocabulary" and value.startswith('"Chemicals"'):
                dropped.add(subject)
            elif predicate == "hasTermType" and value.startswith('"Acronym"'):
                acronyms.add(subject)
    rows = {(concept[len(BASE):-1], *labels[label], status) for concept, label, status in links
            if label in labels and labels[label][1] and label not in acronyms
            and concept.startswith(BASE) and concept not in dropped}
    named = {concept for concept, language, _, status in rows if language == "en" and status == "preferred"}
    rows = {(r[0], chinese_code(r[2]), *r[2:]) if r[1] == "zh" else r for r in rows}
    rows = sorted((r for r in rows if r[0] in named), key=lambda r: (r[0], r[1], r[3] != "preferred", r[2]))
    OUT.mkdir(parents=True, exist_ok=True)
    with lzma.open(OUT / "agrovoc_labels.csv.xz", "wt", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "language", "label", "status"])
        writer.writerows(rows)
    (OUT / "ATTRIBUTION.md").write_text(f"""# AGROVOC labels

- **Credit:** AGROVOC, Food and Agriculture Organization of the United Nations (FAO), and the
  institutions that contribute its translations
- **Address:** <https://www.fao.org/agrovoc/>
- **Licence:** CC BY 3.0 IGO, <https://creativecommons.org/licenses/by/3.0/igo/>
- **Version:** core release, file dated {issued}
- **Retrieved:** 2026-11-26
- **Changes:** preferred and alternative labels in the target languages, extracted from
  `agrovoc_core.nt.zip` by `tools/extract_agrovoc.py`. Taxa, chemicals, replaced concepts and
  acronyms are left out; definitions and notes are not kept. Hungarian õ and û, an encoding
  error in the source, are corrected to ő and ű. Chinese is labelled `zh-Hans` or, where its
  characters are Traditional, `zh-Hant`; the source marks both `zh`. Ids are AGROVOC's own (`c_1234`),
  relative to <http://aims.fao.org/aos/agrovoc/>.
""", encoding="utf8")
    print(f"{len(rows)} labels of {len(named)} concepts; release file {issued}")


if __name__ == "__main__":
    main()
