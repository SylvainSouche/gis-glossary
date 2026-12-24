#!/usr/bin/env python3
"""
extract_iate.py - publish the GIS and sister-field terms of the IATE export as CSV.

Reads sources/open/iate/IATE_export.tbx.xz and writes published/iate/. A concept
is kept when:
- a subject field or one of its English terms matches the GIS patterns (match
  "subject" / "term");
- a subject field belongs to a sister field of GIS, grouped along the INSPIRE
  themes (match "sister", group in sister_field);
- a subject field belongs to a large adjacent field and an English term also
  carries a spatial hint (match "sister-hint").
Matching is broad on purpose, so rows are candidates for review; the match column
lets a build leave out the looser selections.
"""

import csv
import lzma
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "sources" / "open" / "iate" / "IATE_export.tbx.xz"
OUT_DIR = ROOT / "published" / "iate"

NS = "{urn:iso:std:iso:30042:ed-2}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
RETRIEVED = "2026-11-09"
ACKNOWLEDGEMENT = "Download IATE, European Union, 2026"
ADDRESS = "https://iate.europa.eu/download-iate"
METHOD = "automatic selection by tools/extract_iate.py"
LANGUAGES = {
    "en", "fr", "es", "de", "it", "da", "pl", "sl", "el", "ro", "bg", "sk", "sv", "fi",
    "cs", "hr", "nl", "et", "hu", "ga", "lv", "lt", "mt", "pt",
}
SUBJECT = re.compile(
    r"cartograph|geodes|geomat|geographic(al)? information|remote sensing"
    r"|topograph|survey|photogrammetr|spatial",
    re.I,
)
ENGLISH_TERM = re.compile(
    r"geograph|geospatial|geodet|geodes|geomat|cartograph|\bmaps?\b"
    r"|remote sensing|\blidar\b|orthophoto|orthoimage|spatial data"
    r"|coordinate system|georeferenc|digital elevation|digital terrain"
    r"|contour line|contour interval|topograph|cadastr|land register"
    r"|land parcel|satellite imag|\bGIS\b|\bgeoid\b|geodetic datum"
    r"|\braster\b|aerial photo|photogrammetr|isoline",
    re.I,
)
# Sister fields, kept whole. Exact IATE subject field names, grouped along the INSPIRE themes.
SISTER_FIELDS = {
    "hydrology and water": [
        "hydrology", "watercourse", "water management", "water resources", "water policy",
        "water protection", "inland waterway transport", "drinking water", "wastewater",
    ],
    "oceanography and sea": [
        "oceanography", "ocean", "sea", "resources of the sea", "maritime transport",
        "maritime and inland waterway transport", "marine pollution",
    ],
    "meteorology and climate": [
        "meteorology", "climate", "climate change", "adaptation to climate change",
    ],
    "agriculture, forestry and land cover": [
        "forestry", "forest", "deforestation", "agricultural activity",
        "cultivation of agricultural land", "agricultural structures and production",
    ],
    "natural hazards": ["natural disaster", "civil protection"],
    "space and satellite navigation": [
        "space science", "satellite navigation", "space policy", "space transport",
    ],
}
# Large adjacent fields: kept only when an English term also carries a spatial hint.
HINTED_FIELDS = {
    "land use, planning and buildings": [
        "land use", "town planning", "construction and town planning", "building and public works",
        "regions and regional policy", "regional and local authorities",
    ],
    "transport networks": [
        "land transport", "road transport", "rail transport", "transport policy",
        "organisation of transport", "air transport",
    ],
    "statistics and population": ["statistics", "population statistics", "demography and population"],
    "information and data": [
        "information technology and data processing", "data processing", "information processing",
        "information and information processing",
    ],
}
SPATIAL_HINT = re.compile(
    r"\b(land|area|zone|zoning|parcel|plot|site|region|district|municipal|urban|rural"
    r"|settlement|building|address|boundar|border|territor|location|locat|position|spatial"
    r"|geo\w*|map\w*|network|road|street|railway|rail line|track|route|junction|bridge"
    r"|tunnel|port|harbour|airport|runway|waterway|canal|station|grid|census|population"
    r"|statistical unit|NUTS|density|data ?set|dataset|metadata|database|catalogue"
    r"|coordinate|layer|vector|raster|imagery|interoperab|data model|schema|feature)\b",
    re.I,
)
COLUMNS = [
    "concept_id", "language", "term", "term_type", "reliability_code",
    "evaluation", "is_primary", "lifecycle", "subject_fields", "match", "sister_field",
    "source", "source_address", "method", "retrieved",
]
ATTRIBUTION = """# IATE terms for GIS and its sister fields

- **Acknowledgement:** {acknowledgement}
- **Source:** {address}
- **Reuse:** IATE's legal notice says data in the download file is not copyright
  protected and may be reproduced for non-commercial or commercial dissemination.
- **Retrieved:** {retrieved}
- **Changes:** subset selected by subject field and English term with
  `tools/extract_iate.py` (GIS terms, and sister fields grouped along the INSPIRE
  themes), limited to this project's languages, converted to CSV.

Selection is automatic and includes false positives. The European Union accepts
no responsibility for the data and does not endorse this file.
"""


def note(element, *kinds):
    for child in element:
        if child.get("type") in kinds and child.text:
            return child.text.strip()
    return ""


def subject_fields(entry):
    fields = []
    for child in entry.findall(NS + "descrip"):
        if child.get("type") == "subjectField" and child.text:
            fields += [p.strip() for p in re.split(r"[;,]", child.text)]
    return fields


def rows_of(entry):
    fields = subject_fields(entry)
    sections = entry.findall(NS + "langSec")
    english = " | ".join(
        (term.findtext(NS + "term") or "")
        for section in sections if section.get(XML_LANG) == "en"
        for term in section.findall(NS + "termSec")
    )
    by_subject = any(SUBJECT.search(field) for field in fields)
    by_term = bool(ENGLISH_TERM.search(english))
    named = {field.lower() for field in fields}
    sister = [g for g, names in SISTER_FIELDS.items() if named & set(names)]
    hinted = [g for g, names in HINTED_FIELDS.items() if named & set(names)]
    hinted = hinted if hinted and SPATIAL_HINT.search(english) else []
    hits = (("subject", by_subject), ("term", by_term), ("sister", bool(sister)),
            ("sister-hint", bool(hinted) and not sister))
    match = "+".join(n for n, hit in hits if hit)
    if not match:
        return
    sister_field = "; ".join(sister + [g for g in hinted if g not in sister])
    for section in sections:
        language = section.get(XML_LANG)
        if language not in LANGUAGES:
            continue
        for term in section.findall(NS + "termSec"):
            text = (term.findtext(NS + "term") or "").strip()
            if text:
                yield {
                    "concept_id": entry.get("id"),
                    "language": language,
                    "term": text,
                    "term_type": note(term, "termType"),
                    "reliability_code": note(term, "reliabilityCode"),
                    "evaluation": note(term, "administrativeStatus", "evaluation"),
                    "is_primary": note(entry, "isPrimary"),
                    "lifecycle": note(entry, "lifecycle"),
                    "subject_fields": "; ".join(fields),
                    "match": match,
                    "sister_field": sister_field,
                    "source": ACKNOWLEDGEMENT,
                    "source_address": ADDRESS,
                    "method": METHOD,
                    "retrieved": RETRIEVED,
                }


def main():
    rows = []
    with lzma.open(SOURCE) as stream:
        for _, element in ET.iterparse(stream, events=("end",)):
            if element.tag == NS + "conceptEntry":
                rows.extend(rows_of(element))
                element.clear()
    rows.sort(key=lambda r: (int(r["concept_id"]), r["language"], r["term"]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "iate_terms.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (OUT_DIR / "ATTRIBUTION.md").write_text(
        ATTRIBUTION.format(
            acknowledgement=ACKNOWLEDGEMENT, address=ADDRESS, retrieved=RETRIEVED
        ),
        encoding="utf8",
    )
    print(f"{len(rows)} terms from {len({r['concept_id'] for r in rows})} concepts")


if __name__ == "__main__":
    main()
