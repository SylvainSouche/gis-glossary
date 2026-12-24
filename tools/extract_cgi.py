#!/usr/bin/env python3
"""
extract_cgi.py - publish the multilingual labels of the CGI geoscience vocabularies.

    python3 tools/extract_cgi.py PATH/TO/cgi-vocabs.tar.gz

The archive is a GitHub source archive of GeoscienceAustralia/cgi-vocabs at the commit below.
Keeps concepts that have an English preferred label and a label in another target language.
Leaves out Russian (transliterated to Latin script), labels marked doubtful with "?", chemical
symbols filed as labels, and the vocabularies of roles and proportions. Optional characters in
Chinese labels (沉积[作用]) are written out; a bracketed synonym or symbol is removed.
Writes published/cgi-vocabularies/cgi_labels.csv and ATTRIBUTION.md.
"""
import csv
import re
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

from chinese import chinese_code

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "cgi-vocabularies"
COMMIT = "8c732a1d12c0c0743632031a706080164caa51f2"
LANGUAGES = {r["code"] for r in csv.DictReader(open(ROOT / "registry" / "languages.csv", encoding="utf8"))} - {"ru"} | {"zh"}
SKIPPED = re.compile(r"role|proportion|status|unfc|category$|expression", re.I)
BASE = "http://resource.geosciml.org/classifier/cgi/"
PREFIX = re.compile(r"^\s*(?:@prefix|PREFIX)\s+([\w-]*):\s*<([^>]*)>\s*\.?\s*$", re.I | re.M)
SUBJECT = re.compile(r"^(<[^>]+>|[\w-]*:[^\s;,]*)\s", re.M)
LABEL = re.compile(r'skos:(prefLabel|altLabel)\s+((?:\s*,?\s*"(?:[^"\\]|\\.)*"@[A-Za-z-]+)+)')
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"@([A-Za-z]+)')
EAST_ASIAN = {"ja": re.compile("[぀-ヿ一-鿿]"), "zh": re.compile("[一-鿿]"),
              "ko": re.compile("[가-힣]")}


ACUTE = dict(zip("aeiou", "áéíóú"))
UMLAUT = {"ae": "ä", "oe": "ö", "ue": "ü"}


def terms(text, language):
    """The usable terms in one label, with two encoding faults of the source repaired."""
    text = re.sub(r"\s+", " ", re.sub(r"\\(.)", r"\1", text)).strip()
    if language == "es":
        text = re.sub(r"([aeiou])!", lambda m: ACUTE[m[1]], text)  # arse!nico
    elif language == "de":
        text = re.sub(r"[ao]e|(?<![aeqAEQ])ue(?!l)", lambda m: UMLAUT[m[0]], text)  # Lagerstaette; not Quecksilber
    if language not in EAST_ASIAN:
        return [] if not text or re.search(r"[?|�]", text) else [text]
    text = re.sub(r"[\[(（](作用|质|铜|学)[\])）]", r"\1", text)
    text = re.sub(r"[\[(（][^\])）]*[\])）]", "", text)
    return [t.strip() for t in re.split("[；;，,]", text) if EAST_ASIAN[language].search(t)]


def concepts(text):
    prefixes = dict(PREFIX.findall(text))
    body = PREFIX.sub("", text)
    starts = [m.start() for m in SUBJECT.finditer(body)] + [len(body)]
    for start, end in zip(starts, starts[1:]):
        block = body[start:end]
        if not re.search(r"\ba\s+(?:[^;]*,\s*)?skos:Concept\b", block):
            continue
        name = SUBJECT.match(block)[1]
        prefix, _, local = name.partition(":")
        yield name[1:-1] if name.startswith("<") else prefixes[prefix] + local, block


def main():
    rows, doubtful = [], 0
    with tarfile.open(sys.argv[1]) as archive:
        for member in sorted(archive.getmembers(), key=lambda m: m.name):
            if not re.search(r"/vocabularies/.*\.ttl$", member.name) or SKIPPED.search(Path(member.name).stem):
                continue
            for uri, block in concepts(archive.extractfile(member).read().decode("utf8")):
                labels = defaultdict(dict)
                for kind, literals in LABEL.findall(block):
                    for text, language in LITERAL.findall(literals):
                        if language.lower() in LANGUAGES:
                            found = terms(text, language.lower())
                            doubtful += not found
                            for term in found:
                                status = "preferred" if kind == "prefLabel" else "admitted"
                                if labels[language.lower()].get(term) != "preferred":
                                    labels[language.lower()][term] = status
                labels = {l: t for l, t in labels.items() if t}
                if len(labels) < 2 or "preferred" not in labels.get("en", {}).values():
                    continue
                rows += [(uri.replace(BASE, ""), chinese_code(term) if language == "zh" else language, term, status) for language in sorted(labels)
                         for term, status in sorted(labels[language].items(), key=lambda t: (t[1] != "preferred", t[0]))]
    rows = sorted(set(rows), key=lambda r: (r[0], r[1], r[3] != "preferred", r[2]))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "cgi_labels.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "language", "label", "status"])
        writer.writerows(rows)
    (OUT / "ATTRIBUTION.md").write_text(f"""# CGI geoscience vocabulary labels

- **Credit:** Commission for the Management and Application of Geoscience Information (CGI) of the
  International Union of Geological Sciences (IUGS), Geoscience Terminology Working Group
- **Address:** <https://github.com/GeoscienceAustralia/cgi-vocabs>
- **Licence:** CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/>, stated in the README and
  LICENSE of that repository
- **Version:** commit `{COMMIT}` (2025-10-15)
- **Retrieved:** 2026-12-16
- **Origin of the translations:** the change notes of the lithology vocabulary say its labels in
  other languages come from the Multi-lingual Thesaurus of Geosciences and the Asian
  Multi-lingual Thesaurus of Geosciences. The other vocabularies were not checked for this.
- **Changes:** preferred and alternative labels in the target languages, extracted by
  `tools/extract_cgi.py`; definitions are not kept. Left out: concepts in English only, Russian
  labels (written in Latin script in the source), {doubtful} labels marked doubtful or holding only a
  symbol, and the vocabularies of roles, categories, statuses and proportions. Optional characters
  in Chinese labels are written out and bracketed synonyms removed. Two encoding faults are
  repaired: `e!` for é in Spanish, and ae, oe, ue for ä, ö, ü in German. Ids are relative to
  <{BASE}>.
""", encoding="utf8")
    print(len(rows), "labels of", len({r[0] for r in rows}), "concepts; unusable labels", doubtful)


if __name__ == "__main__":
    main()
