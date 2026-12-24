#!/usr/bin/env python3
"""
extract_eurovoc.py - publish EuroVoc preferred terms in the fields near GIS.

    python3 tools/extract_eurovoc.py FOLDER

FOLDER holds the Excel exports eurovoc_export_LANG.xlsx of the Publications Office
(https://op.europa.eu/en/web/eu-vocabularies/dataset/-/resource?uri=http://publications.europa.eu/resource/dataset/eurovoc).
Keeps preferred terms of concepts in the microthesauri listed below. Non-preferred entries are
search aids, often narrower or broader than the concept, and are left out. The loader only
attaches these concepts to ones other sources start.
Writes published/eurovoc/eurovoc_terms.csv.xz and ATTRIBUTION.md.
"""
import csv
import lzma
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "eurovoc"
LANGUAGES = {r["code"] for r in csv.DictReader(open(ROOT / "registry" / "languages.csv", encoding="utf8"))}
# Fields, and single microthesauri of other fields: regions, population, town planning, documentation, computing.
KEPT = re.compile(r"^(36|48|52|56|66|68|72)|^(1616|2816|2846|3221|3226|3231|3236|6411)")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def sheet(path):
    """Rows of the first sheet, as {column letter: text}."""
    with zipfile.ZipFile(path) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared = ["".join(t.text or "" for t in item.iter(NS + "t"))
                      for item in ET.fromstring(archive.read("xl/sharedStrings.xml")).iter(NS + "si")]
        name = min(n for n in archive.namelist() if n.startswith("xl/worksheets/sheet"))
        for row in ET.fromstring(archive.read(name)).iter(NS + "row"):
            cells = {}
            for cell in row.iter(NS + "c"):
                value = cell.find(NS + "v")
                if value is None:
                    text = "".join(t.text or "" for t in cell.iter(NS + "t"))
                else:
                    text = shared[int(value.text)] if cell.get("t") == "s" else value.text
                cells[re.sub(r"\d", "", cell.get("r"))] = re.sub(r"\s+", " ", text or "").strip()
            yield cells


def main():
    terms = {}
    for path in sorted(Path(sys.argv[1]).glob("eurovoc_export_*.xlsx")):
        language = path.stem[-2:]
        if language not in LANGUAGES:
            continue
        rows = sheet(path)
        header = next(rows)
        assert (header["A"], header["B"], header["D"], header["E"]) == ("ID", "TERMS (PT-NPT)", "PT", "MT"), path
        for row in rows:
            if row.get("B") and not row.get("D") and not row.get("C"):
                terms.setdefault(row["A"], {})[language] = (row["B"], row.get("E", "")[:4])
    kept = {i: t for i, t in terms.items() if "en" in t and KEPT.match(t["en"][1])}
    rows = [(i, t["en"][1], language, t[language][0]) for i, t in sorted(kept.items()) for language in sorted(t)]
    OUT.mkdir(parents=True, exist_ok=True)
    with lzma.open(OUT / "eurovoc_terms.csv.xz", "wt", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["id", "microthesaurus", "language", "term"])
        writer.writerows(rows)
    (OUT / "ATTRIBUTION.md").write_text("""# EuroVoc terms

- **Credit:** © European Union, EuroVoc, Publications Office of the European Union
- **Address:** <https://op.europa.eu/en/web/eu-vocabularies/eurovoc>
- **Licence:** reuse allowed with acknowledgement, Commission Decision 2011/833/EU,
  <http://data.europa.eu/eli/dec/2011/833/oj>, the licence given for every distribution in the
  EuroVoc record of data.europa.eu (read 2026-12-16)
- **Version:** 20260708-0
- **Retrieved:** 2026-09-01
- **Changes:** preferred terms in the target languages for the subject areas near GIS, extracted
  from the Excel exports by `tools/extract_eurovoc.py`. Non-preferred entries, relations and the
  other subject areas are left out. Ids are EuroVoc's own, relative to <http://eurovoc.europa.eu/>.
""", encoding="utf8")
    print(len(rows), "terms of", len(kept), "concepts, of", len(terms))


if __name__ == "__main__":
    main()
