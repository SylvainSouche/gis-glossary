#!/usr/bin/env python3
"""
extract_ekilex.py - publish the Estonian termbases of Sõnaveeb near our field (CC BY 4.0).

    python3 tools/fetch_ekilex.py geoinf
    python3 tools/fetch_ekilex.py kas
    python3 tools/fetch_ekilex.py gmt
    python3 tools/fetch_ekilex.py plan
    python3 tools/fetch_ekilex.py lim
    python3 tools/fetch_ekilex.py mtkl
    python3 tools/extract_ekilex.py

Writes the terms and the definitions, keyed by Ekilex concept number. A definition quoted from another author is
left out; its source is named instead. FIX holds the names corrected by hand; `original` keeps the source's form.
"""
import csv
import html
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASETS = {"geoinf": "geoinformaatika-et", "kas": "kaugseire-et", "gmt": "geomorfoloogia-et",
            "plan": "planeerimine-et", "lim": "limnoloogia-et", "mtkl": "meteoroloogia-et"}
LANGUAGE = {"est": "et", "eng": "en", "rus": "ru", "deu": "de", "fra": "fr", "spa": "es"}
# Ekilex's marks: proposal, preferred, avoid, former, tolerated, questionable.
STATUS = {"ettepanek": "proposed", "eelistatud": "preferred", "väldi": "deprecated", "endine": "superseded",
          "mööndav": "admitted", "küsitav": "unknown", None: "unknown"}
# Geoinformatics: the termbase's own committee (GIS) and the textbook by its three members. Remote sensing: its experts.
# Spatial planning: its working group (Plan). Limnology: its author, Toomas Kõiv (LIM-TERM). Meteorology: the
# committee of the Estonian Meteorological Society (EMS).
OWN = {"EMS toimkond", "Plan", "LIM-TERM", "GIS", "Roosaare jt, 2019", "kaugseire ekspert", "kosmosetehnoloogia ekspert", "Ekspert. TÜ Tartu ob..."}
# Misspellings, and capitals that are not part of the name.
FIX = {
    "Analytical Hierarechy Process": "analytical hierarchy process",
    "line smooting": "line smoothing",
    "tesselation": "tessellation",
    "koropleetkaaart": "koropleetkaart",
    "dimensional synthesis (of measurements)": "dimensional synthesis",
    "radiometrical resolution": "radiometric resolution",
    "shoreline lenght": "shoreline length",
    "maximum lenght": "maximum length",
    "water desinfection": "water disinfection",
    "sonde а tourbe": "sonde à tourbe",  # Cyrillic а
    "рrimitive water": "primitive water",  # Cyrillic р
    "Spatial planning": "spatial planning",
    "cadastral unit intended puropse": "cadastral unit intended purpose",
    "katastriüksuse sihtotsarve": "katastriüksuse sihtotstarve",
    "Kuurortlinn": "kuurortlinn",
    "atmspheric electricity": "atmospheric electricity",
    "aerodynamicfally smooth surface": "aerodynamically smooth surface",
    "capasity of the wind": "capacity of the wind",
    "Chappius bands": "Chappuis bands",
    "litosphere": "lithosphere",
    "snow blidness": "snow blindness",
    "Stefan-Boltzman constant": "Stefan-Boltzmann constant",
    "West-Indian hurrican": "West Indian hurricane",
    "light period of (the) day": "light period of the day",
    "friction (boundary) layer": "friction layer",
    "(police) station": "station",
    "период (временного ряда)": "период временного ряда",
    "слой Еs": "слой Es",  # Cyrillic Е
    "Ruumiline visioon": "ruumiline visioon",
    "Planeeringu seletuskiri": "planeeringu seletuskiri",
    "crescentric gouge": "crescentic gouge",
    "crescentric striae": "crescentic striae",
    "scerry": "skerry",
    "scerry island": "skerry island",
    "crag and tail (formations)": "crag and tail formations",
    "Synthetic Aperture Radar interferometry": "synthetic aperture radar interferometry",
} | {name: name.lower() for name in (
    "Ground Control Point", "DataBase Management System", "Location Based Social Network", "Digital Surface Model",
    "Digital Terrain Model", "Travelling Salesperson Problem", "Coordinate Geometry", "Land Information System",
    "Land Use and Land Cover Change", "Best Linear Unbiased Estimate", "Geospatial Web Services",
    "Structured Query Language", "Body of Knowledge", "Service Area")}


def write(path, rows):
    with open(path, "w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def extract(dataset, used):
    terms, definitions = [], []
    for concept in json.loads((ROOT / "cache" / "ekilex" / f"{dataset}.json").read_text("utf8"))["meanings"]:
        key, details = concept["meaningId"], concept["details"]
        state = {lexeme["lexemeWord"]["wordId"]: lexeme["lexemeValueStateCode"]
                 for group in details["lexemeLangGroups"] for lexeme in group["lexemes"]}
        for word in concept["meaningWords"]:
            original = word["wordValue"]
            text = " ".join(html.unescape(FIX.get(original, original)).replace("\u0301", "").replace("`", "'").split())  # Russian stress marks
            if text == "трансект":  # filed as German
                word["lang"] = "rus"
            used.add(original)
            short = text.isupper() or "l" in (word["wordTypeCodes"] or []) and not text.islower()  # sonar is a word
            terms.append({"key": key, "language": LANGUAGE[word["lang"]], "text": text,
                          "type": "abbreviation" if short else "term", "status": STATUS[state[word["wordId"]]],
                          "original": original if original != text else ""})
        for group in details["definitionLangGroups"] or []:
            for definition in group["definitions"]:
                sources = sorted({s["sourceName"] for s in definition["sourceLinks"] or []})
                language, text = LANGUAGE[definition["lang"]], definition["value"]
                text = text.replace("ō", "õ") if language == "et" else text
                if text.startswith("andmetabelite ühendamisel"):  # Estonian text filed as English
                    language = "et"
                definitions.append({"key": key, "language": language, "text": text if set(sources) <= OWN else "",
                                    "source": " | ".join(sources)})
    out = ROOT / "published" / DATASETS[dataset]
    out.mkdir(exist_ok=True)
    terms.sort(key=lambda r: (r["key"], ["et", "en", "de", "fr", "es", "ru"].index(r["language"])))
    write(out / "terms.csv", terms)
    write(out / "definitions.csv", definitions)
    print(out.name, len({r["key"] for r in terms}), "concepts;", dict(Counter(r["language"] for r in terms)), "terms;",
          sum(1 for r in definitions if r["text"]), "definitions,", sum(1 for r in definitions if not r["text"]), "left out")


def main():
    used = set()
    for dataset in DATASETS:
        extract(dataset, used)
    if set(FIX) - used:
        print("corrections not used:", set(FIX) - used)


if __name__ == "__main__":
    main()
