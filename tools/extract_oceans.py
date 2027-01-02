#!/usr/bin/env python3
"""Write published/oceans-vocabulary/ from the Vocabulaire des océans (DGLFLF and Realiter, 2026 edition).

The spreadsheet is saved by hand as cache/oceans/oceans.xlsx, from the "xlsx" link of
https://www.culture.fr/franceterme/Nos-publications/Vocabulaire-des-oceans (Licence Ouverte 2.0). A cell holds several
names, each with a grammar label and sometimes a country: "surgencia, s.f. [ES]". Only the French definitions of the CELF
and the DGLFLF, the publisher, are kept; those of the Office québécois de la langue française and the Italian ones of the
ZooCor corpus are other authors'. Names read and found to mean another thing are in DROP. CHOSEN lists the concepts
worth adding when the glossary has none of that name.
"""
import csv
import html
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = {"M": "en", "D": "fr", "F": "it", "H": "ca", "I": "es", "J": "gl", "K": "pt", "L": "ro"}
GRAMMAR = re.compile(r"(?:^|(?<=[\s,)]))(?:[nsmf]|pl)\.(?:\s*/?\s*(?:[nsmf]|pl)\b\.?)*")
CHOSEN = """
A-04 A-08 A-11 A-15 A-18 A-24 A-27 A-28 A-31 A-33 A-34 A-35 A-40 A-42 A-43 A-48 A-49 A-50 A-51 A-53 A-54 A-55 A-56
B-01 B-05 B-10 B-11 B-12 B-19 B-37 B-43
C-02 C-03 C-06 C-10 C-12 C-13 C-14 C-15 C-16 C-26 C-28 C-29 C-31 C-34 C-35 C-36 C-39 C-45 C-49
D-04 E-02 E-03 E-04 E-08 E-09 E-20 E-21 E-22
"""
# Names that mean another thing (longline fishing as "bottom line"), or something wider or narrower than the concept
# (glacier melt for sea ice, "climate change" for its human part).
DROP = {
    ("A-06", "it"): "ghiaccio marino", ("A-06", "es"): "hielo a la deriva", ("A-16", "ro"): "golf",
    ("A-19", "pt"): "tômbolo", ("A-23", "en"): "littoral zone", ("A-27", "es"): "manglar de franja",
    ("A-28", "es"): "manglar sobrelavado", ("A-31", "es"): "laminarias|alga", ("A-31", "ro"): "alge marine brune",
    ("A-35", "ca"): "regressió de la costa|regressió del litoral", ("A-41", "en"): "tidal dynamics",
    ("A-45", "es"): "restauración ambiental", ("A-47", "pt"): "revestimento de margem",
    ("A-47", "ro"): "sistem de protecție a malurilor|structură de protecție a malurilor",
    ("A-48", "en"): "restoring estuarine", ("A-48", "es"): "restauración ecológica", ("A-49", "ro"): "îndiguire",
    ("A-50", "es"): "anegamiento", ("A-53", "es"): "desierto costero", ("B-05", "es"): "zona pelágica",
    ("B-05", "ro"): "zonă pelagică", ("B-15", "pt"): "espécie invasora",
    ("B-41", "it"): "prateria di Posidonia oceanica|prateria di posidonia",
    ("B-41", "ro"): "pajiște de iarbă de mare Posidonia|pajiște de Posidonia",
    ("C-03", "fr"): "pollution sonore", ("C-03", "it"): "inquinamento acustico", ("C-03", "es"): "contaminación acústica",
    ("C-03", "pt"): "poluição sonora", ("C-03", "ro"): "poluare sonoră", ("C-04", "fr"): "changement climatique",
    ("C-04", "it"): "cambiamento climatico", ("C-04", "es"): "cambio climático",
    ("C-04", "pt"): "alteração climática|mudança climática", ("C-04", "ro"): "schimbări climatice",
    ("C-10", "fr"): "désoxygénation", ("C-10", "es"): "desoxigenación", ("C-10", "ro"): "dezoxigenare",
    ("C-16", "en"): "thermal expansion", ("C-16", "ca"): "expansió tèrmica|dilatació tèrmica",
    ("C-16", "ro"): "expansiune termică", ("C-22", "fr"): "accumulation", ("C-23", "fr"): "amplification",
    ("C-28", "it"): "scioglimento dei ghiacciai", ("C-28", "ro"): "topirea ghețarilor",
    ("C-28", "es"): "pérdida de hielo|derretimiento de los glaciares|deshielo glaciar",
    ("C-29", "it"): "declino del ghiaccio marino artico", ("C-30", "it"): "emissioni antropiche",
    ("C-31", "en"): "greenhouse effect", ("C-31", "fr"): "effet de serre", ("C-32", "ro"): "emisie",
    ("C-38", "ro"): "substanțe toxice", ("C-45", "es"): "escorrentía agrícola",
    ("C-45", "pt"): "lixiviação de fertilizantes", ("D-03", "en"): "stake-net fishing", ("D-26", "ro"):
    "depășirea cotelor de pescuit", ("D-47", "en"): "bottom line|ground line|foot line", ("E-07", "en"): "wave-induced motion",
    ("E-08", "ro"): "centrală electrică hidropneumatică acționată de valuri", ("E-11", "it"): "moto ondoso",
    ("E-11", "pt"): "onda", ("E-15", "en"): "hydropower", ("E-19", "en"): "ocean thermal energy conversion|OTEC",
    ("E-19", "it"): "OTEC", ("E-21", "ro"): "energie geotermală"}
# Misprints, and the one name that has commas of its own.
FIX = {
    ("C-27", "pt"): ("onda calor marinha", "onda de calor marinha"), ("C-50", "es"): ("s.fpl.", "s.f.pl."),
    ("D-24", "en"): ("illegal, unreported", "illegal; unreported"), ("D-24", "fr"): ("illicite, non", "illicite; non"),
    ("D-24", "it"): ("illegale, non", "illegale; non"), ("D-24", "pt"): ("ilegal, não", "ilegal; não"),
    ("D-42", "en"): ("tragged", "dragged"), ("E-17", "pt"): (" PT]", " [PT]"), ("E-20", "pt"): ("témica", "térmica")}


def text_of(xml):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", xml)).split())


def read_rows(path):
    """Yield the rows of the sheet of terms as {column: text}."""
    with zipfile.ZipFile(path) as book:
        strings = [text_of(s) for s in re.findall(r"<si>(.*?)</si>", book.read("xl/sharedStrings.xml").decode(), re.S)]
        sheet = book.read("xl/worksheets/sheet2.xml").decode()
    for row in re.findall(r"<row.*?</row>", sheet, re.S):
        cells = re.findall(r'<c r="([A-Z]+)\d+"[^>]* t="s"[^>]*><v>(\d+)</v>', row)
        cells = {column: strings[int(index)] for column, index in cells}
        if re.fullmatch(r"[A-E]-\d\d", cells.get("A", "")):
            yield cells


def names(key, language, cell):
    """Yield (name, type) for each name of a cell, without grammar labels, countries and remarks."""
    cell = re.sub(r"\[[^]]*\]", ",", cell.replace(*FIX.get((key, language), ("", "")))).replace("’", "'")
    if language == "ro":
        cell = cell.translate(str.maketrans("şţŞŢ", "șțȘȚ"))
    dropped = DROP.get((key, language), "").split("|")
    missing = set(filter(None, dropped))
    for part in GRAMMAR.sub(",", cell).split(","):
        short = re.findall(r"\(([A-Z]{2,}[a-z]?)\)", part)
        name = " ".join(re.sub(r"\([^)]*\)", " ", part).split()).strip(" .").replace(";", ",")
        if name and name not in dropped:
            yield name, "abbreviation" if re.fullmatch(r"[A-Z]{3,}", name) else "term"
        missing.difference_update([name, *short])
        for abbreviation in short:
            if abbreviation not in dropped:
                yield abbreviation, "abbreviation"
    if missing:
        raise SystemExit(f"{key} {language}: not in the source: {missing}")


def main():
    out = ROOT / "published" / "oceans-vocabulary"
    out.mkdir(parents=True, exist_ok=True)
    terms, definitions, keys = [], [], []
    for cells in read_rows(ROOT / "cache" / "oceans" / "oceans.xlsx"):
        key = cells["A"]
        keys.append(key)
        for column, language in COLUMNS.items():
            found = dict.fromkeys(names(key, language, cells.get(column, "")))
            for position, (name, kind) in enumerate(found):
                terms.append((key, language, name, kind, "unknown" if position else "preferred", cells[column]))
        definition = re.fullmatch(r"(.*?)\s*\((?:CELF|DGLFLF), \d{4}\)\s*", cells.get("E", ""))
        if definition:
            definitions.append((key, "fr", definition.group(1)))
    wrong = {key for key in CHOSEN.split() if key not in keys}
    if wrong:
        raise SystemExit(f"chosen but not published: {wrong}")
    for name, header, rows in (
            ("terms.csv", ("key", "language", "text", "type", "status", "original"), terms),
            ("definitions.csv", ("key", "language", "text"), definitions),
            ("chosen.csv", ("key",), [(key,) for key in CHOSEN.split()])):
        with open(out / name, "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
    print(len(keys), "concepts,", len(terms), "terms,", len(definitions), "definitions,", len(CHOSEN.split()), "chosen")


if __name__ == "__main__":
    main()
