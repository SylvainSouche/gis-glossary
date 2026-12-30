#!/usr/bin/env python3
"""
extract_geoinformatics_sl.py - publish the Slovenian geoinformatics dictionary of project V2-2133 (CC BY 4.0).

    python3 tools/extract_geoinformatics_sl.py REPORT.pdf

The input is the project's final report from https://podatki.gov.si/dataset/vecjezicni-slovar-za-podrocje-geoinformatike-studija
(annex 1, read with pdftotext). Stress marks and grammar are removed from the headwords. FIX holds the names
corrected by hand; the original is kept in the column `corrected`. Names are separated by " | ".
"""
import csv
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "geoinformatics-sl" / "geoinformatics_terms.csv"
STRESS = {"\u0300", "\u0301", "\u0302", "\u0311"}
FOOTER = re.compile(r"Večjezični slovar za področje geoinformatike\.|Končno poročilo projekta CRP|^\s*\d+\s*$")
GRAMMAR = re.compile(r"^(-.*|ega|pasú|čása|\[.*\])$")

# Original name: corrected names. Spelling, capitals, German endings, and names cut short.
FIX = {
    "atribute data": "attribute data",
    "Time attribute": "time attribute",
    "Cadaster": "cadaster",
    "Benchmark": "benchmark",
    "franciscean cadastre": "Franciscean cadastre",
    "object coordinate system n": "object coordinate system",
    "Top of the Atmosphere Reflectance": "top of the atmosphere reflectance",
    "bottom of the atomsphere": "bottom of the atmosphere reflectance",
    "TOA Reflectance image": "TOA reflectance image",
    "Top of the Atmosphere Reflectance image": "top of the atmosphere reflectance image",
    "bottom of the atomsphere reflectance image": "bottom of the atmosphere reflectance image",
    "Luftbild Photogrammetrie": "Luftbildphotogrammetrie",
    "raumzeitcliches Daten": "raumzeitliche Daten",
    "geographisches Daten": "geographische Daten",
    "räumliches Daten": "räumliche Daten",
    "Ökologischer Fehlschluss": "ökologischer Fehlschluss",
    "Franciszäische Kataster": "franziszeischer Kataster",
    "Geodätische Beobachtung": "geodätische Beobachtung",
    "Geodätischer Punkt": "geodätischer Punkt",
    "Geometrischer Schwerpunkt": "geometrischer Schwerpunkt",
    "öffentliche Infrastrukturv": "öffentliche Infrastruktur",
    "graphisces Kataster": "graphisches Kataster",
    "Informatkonsinfrastruktur": "Informationsinfrastruktur",
    "Geodateninfrastruktur in der Europäischen Gemeinschaf": "Geodateninfrastruktur in der Europäischen Gemeinschaft",
    "Katatsergrenze": "Katastergrenze",
    "Reflexionstrahlung": "Reflexionsstrahlung",
    "panchromatishes Bild": "panchromatisches Bild",
    "pachromatischer Sensor": "panchromatischer Sensor",
    "panchoratische Beobachtung": "panchromatische Beobachtung",
    "Datenmodel": "Datenmodell",
    "TOA Reflektivitätsbild": "TOA-Reflektivitätsbild",
    "räumliche extensive Eigenschaft": "räumlich extensive Eigenschaft",
    "räumliche intensive Eigenschaft": "räumlich intensive Eigenschaft",
    "radiometrsiche Auflösung": "radiometrische Auflösung",
    "Satelliten Photogrammetrie": "Satellitenphotogrammetrie",
    "spektraler Reflektanz": "spektrale Reflektanz",
    "spektraler Eigenshaftsraum": "spektraler Eigenschaftsraum",
    "multispectrale Beobachtung": "multispektrale Beobachtung",
}
# The report gives "Daten" (data) for database; its own cross-reference "baza podatkov" has Datenbank.
FIX_ENTRY = {("podatkovna baza", "Daten"): "Datenbank"}


def plain(text):
    """Remove the stress marks, which are not part of the spelling; č, š and ž stay."""
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", text) if c not in STRESS))


def blocks(pdf):
    """Return the lines of each entry of annex 1. An entry starts at the margin, its other lines are indented."""
    text = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    text = text[text.rindex("Izpis iztočnic iz slovarja"):text.rindex("Priloga 2: Izpis razširjenega")]
    text = text[text.index("Delovna verzija") + len("Delovna verzija"):]
    found = []
    for page in text.split("\f"):
        lines = [line.rstrip() for line in page.split("\n") if line.strip() and not FOOTER.search(line)]
        margin = min((len(line) - len(line.lstrip()) for line in lines), default=0)
        for line in lines:
            if len(line) - len(line.lstrip()) == margin:
                found.append([line.strip()])
            else:
                found[-1].append(line.strip())
    return found


def head(line):
    """Split 'aêrofotogrametríja -e ž text' into the headword and the text."""
    match = re.match(r"(.+?) (?:m|ž|s) (?:mn\. )?(?=\S)", line)
    words = match[1].split()
    while GRAMMAR.match(words[-1]):
        words.pop()
    return plain(" ".join(words)), line[match.end():].removeprefix("* ")


def names(headword, value, german, corrected):
    result = []
    for name in value.split(", "):
        name = re.sub(r" [mfn]$", "", name.strip()) if german else name.strip()
        if name in ("--", ""):
            continue
        fixed = FIX_ENTRY.get((headword, name)) or FIX.get(name, name)
        if fixed != name:
            corrected.append(name)
        result.append(fixed)
    return result


def main():
    rows, references = [], []
    for lines in blocks(sys.argv[1]):
        headword, first = head(lines[0])
        senses, field = [], None
        for line in [first] + lines[1:]:
            label = re.match(r"(ang|nem)\.:? *(.*)", line)
            sense = re.match(r"(\d)\. (.*)", line)
            if label:
                field = label[1]
                senses[-1][field] = label[2]
            elif sense and int(sense[1]) == len(senses) + 1 or not senses:
                field = "text"
                senses.append({"text": sense[2] if sense else line})
            else:
                senses[-1][field] += " " + line
        for number, sense in enumerate(senses, 1):
            text = re.sub(r"(\w)- (?=\w)", r"\1-", sense["text"])
            if text[0] in "→↔":
                references.append((headword, plain(re.sub(r" \([\d, ]+\)$", "", text[2:]))))
                continue
            definition, _, synonyms = text.partition(" S: ")
            corrected = []
            rows.append({
                "key": f"{headword}#{number}", "sl": headword,
                "synonyms": " | ".join(plain(s.strip()) for s in synonyms.split(", ") if s),
                "en": " | ".join(names(headword, sense["ang"], False, corrected)),
                "de": " | ".join(names(headword, sense["nem"], True, corrected)),
                "definition": definition, "corrected": " | ".join(corrected)})
    # A cross-reference names a synonym; the entry it points to nearly always lists it already.
    for name, target in references:
        entries = [row for row in rows if row["sl"] == target]
        if not entries:
            print("cross-reference to no entry:", name, "->", target)
        elif not any(name in row["synonyms"].split(" | ") for row in entries):
            entries[0]["synonyms"] = " | ".join(filter(None, [entries[0]["synonyms"], name]))
    unused = set(FIX) - {c for row in rows for c in row["corrected"].split(" | ")}
    if unused:
        print("corrections not used:", unused)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "senses of", len({r["sl"] for r in rows}), "terms;", len(references), "cross-references")


if __name__ == "__main__":
    main()
