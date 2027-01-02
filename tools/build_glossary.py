#!/usr/bin/env python3
"""
build_glossary.py - build build/glossary.sqlite from the published term lists.

Loads each source as it stands, then groups entries whose English terms match
exactly. Those groups are candidates: an exact match does not prove the same
sense, so a group is marked ambiguous when one source has several entries in it.
"""

import csv
import io
import lzma
import tarfile
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATABASE = ROOT / "build" / "glossary.sqlite"
SCHEMA = ROOT / "schema" / "glossary.sql"
MLGT = ROOT / "published" / "iso-mlgt" / "mlgt_terms.csv"
IATE = ROOT / "published" / "iate" / "iate_terms.csv"
GUI = ROOT / "published" / "qgis-gui"

TERM_TYPES = {
    "expression": "term", "fullForm": "term", "shortForm": "term",
    "abbreviation": "abbreviation", "phrase": "phrase", "formula": "formula",
}
IATE_STATUS = {
    "preferredTerm-admn-sts": "preferred", "admittedTerm-admn-sts": "admitted",
    "deprecatedTerm-admn-sts": "deprecated", "supersededTerm-admn-sts": "superseded",
    "proposedTerm-admn-sts": "proposed",
}


def normalize(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip().lower()


def normalize_label(text):
    """Forgiving form for matching labels: no accents, case or ellipsis."""
    text = text.replace("\u2026", "").replace("...", "").replace("\u2019", "'")
    text = "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", text).strip(" :").lower()


def load_gui_labels(db):
    commit = (GUI / "commit.txt").read_text(encoding="utf8").strip()
    with lzma.open(GUI / "qgis_gui_labels.csv.xz", "rt", encoding="utf8", newline="") as stream:
        db.executemany(
            "INSERT OR IGNORE INTO gui_label (application, version, context, source_text, language,"
            " translation, source_normalized, translation_normalized) VALUES (?,?,?,?,?,?,?,?)",
            (("qgis", commit, r["context"], r["source_text"], r["language"], r["translation"],
              normalize_label(r["source_text"]), normalize_label(r["translation"]))
             for r in csv.DictReader(stream)),
        )


SNORRE = ROOT / "sources" / "open" / "snorre" / "snorre.tar.gz"
SNORRE_COLUMNS = {
    "nb": ("Bokmål", "BokmålSynonym", "BokmålForkortelse"),
    "nn": ("Nynorsk", "NynorskSynonym", "NynorskForkortelse"),
    "en": ("Engelsk", "EngelskSynonym", "EngelskForkortelse"),
    "fr": ("Fransk", "FranskSynonym", "FranskForkortelse"),
    "de": ("Tysk", "TyskSynonym", "TyskForkortelse"),
}


def load_snorre(db):
    """Load the SNORRE word list: main term preferred, synonym admitted, abbreviation."""
    with tarfile.open(SNORRE) as archive:
        stream = io.TextIOWrapper(archive.extractfile("snorre/snorre.txt"), encoding="latin1")
        rows = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "snorre", "SNORRE word list, copyright Standard Norge",
        "https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-24/",
        "CC BY 4.0 (Språkbanken sbr-24); credit Standard Norge", "2026-11-09"))
    for row in rows:
        entry = db.execute("INSERT INTO entry (source_id, source_key) VALUES ('snorre', ?)",
                           (row["TermEntryId"],)).lastrowid
        for language, (main, synonym, abbreviation) in SNORRE_COLUMNS.items():
            for column, term_type, status in ((main, "term", "preferred"), (synonym, "term", "admitted"),
                                              (abbreviation, "abbreviation", "unknown")):
                text = (row.get(column) or "").strip()
                if text:
                    db.execute(
                        "INSERT INTO term (entry_id, language, text, normalized, term_type, status)"
                        " VALUES (?,?,?,?,?,?)",
                        (entry, language, text, normalize(text), term_type, status))


LISA = ROOT / "published" / "lisa" / "lisa_terms.csv"


def load_lisa(db):
    """Load the LÍSA Icelandic-English pairs as one entry per headword.

    LÍSA confirmed the list is open to everyone (published/lisa/README.md); without the file
    the build goes on without LÍSA.
    """
    if not LISA.exists():
        print("LÍSA term pairs not found; building without LÍSA (see published/lisa/README.md)")
        return
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "lisa-glossary", "Orðalisti LÍSU; LÍSA, organisation for geographical information in Iceland",
        "https://landupplysingar.is/index.php/ordalistar/", "Open to everyone per LÍSA; treated as compatible with CC BY-SA 4.0; terms only", "2026-11-10"))
    entries = {}
    for row in read(LISA):
        if row["entry"] not in entries:
            entries[row["entry"]] = db.execute(
                "INSERT INTO entry (source_id, source_key) VALUES ('lisa-glossary', ?)", (row["entry"],)).lastrowid
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entries[row["entry"]], "en", row["english"], normalize(row["english"]), "preferred"))
        db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                   (entries[row["entry"]], "is", row["term"], normalize(row["term"]), row["status"]))


GEONORGE_CODELISTS = ROOT / "published" / "geonorge-metadata-codelists" / "geonorge_codelists.csv"
GEONORGE_RESOURCES = ROOT / "published" / "geonorge-resources"


def load_geonorge_codelists(db):
    """Load Geonorge metadata code list values: one entry per value, nb and en names."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "geonorge-metadata-codelists", "Geonorge metadata code lists, Kartverket",
        "https://register.geonorge.no/metadata-kodelister",
        "No licence stated; names and codes only", "2026-11-12"))
    seen = set()
    for row in read(GEONORGE_CODELISTS):
        if not row["nb"] or not row["en"] or row["nb"] == row["en"] or row["id"] in seen:
            continue
        seen.add(row["id"])
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("geonorge-metadata-codelists", row["id"], row["code_list"])).lastrowid
        for language in ("nb", "en"):
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entry, language, row[language], normalize(row[language]), "preferred"))


CORINE_NO = ROOT / "published" / "corine-land-cover-no" / "clc_nomenclature_nb_en.csv"


def load_corine_no(db):
    """Load the CORINE Land Cover classes, one entry per CLC code, Bokmål and English names.

    The CLC code is the source key: other national nomenclatures join on it, not on words.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "corine-land-cover-no", "CORINE Land Cover nomenclature, Norwegian (NIBIO)",
        "https://register.geonorge.no/tegneregler/clc-corine-land-cover",
        "NLOD 1.0 (dataset legend); class names and codes only", "2026-11-13"))
    for row in read(CORINE_NO):
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("corine-land-cover-no", f"clc:{row['code']}", f"CLC level {row['level']}")).lastrowid
        for language in ("nb", "en"):
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entry, language, row[language], normalize(row[language]), "preferred"))


GEMET = ROOT / "published" / "gemet" / "gemet_labels.csv.xz"


def load_gemet(db):
    """Load GEMET concepts and groups: one entry per GEMET id, labels in the target languages."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "gemet", "GEMET, General Multilingual Environmental Thesaurus, EEA",
        "https://www.eionet.europa.eu/gemet/", "CC BY 4.0; credit the EEA", "2026-11-13"))
    entries = {}
    with lzma.open(GEMET, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            if row["id"] not in entries:
                entries[row["id"]] = db.execute(
                    "INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                    ("gemet", row["id"], row["kind"])).lastrowid
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entries[row["id"]], row["language"], row["label"], normalize(row["label"]), row["status"]))


AGROVOC = ROOT / "published" / "agrovoc" / "agrovoc_labels.csv.xz"


def singular(text):
    """Singular of the last English word of a term, by spelling."""
    for ending, replacement in (("ies", "y"), ("sses", "ss"), ("shes", "sh"), ("ches", "ch"), ("xes", "x"), ("s", "")):
        if len(text) > len(ending) + 2 and text.endswith(ending) and not text.endswith(("ss", "us", "is")):
            return text[:-len(ending)] + replacement
    return text


LATER_SOURCES = {"inspire-registry", "cgi-vocabularies", "usgs-is-en", "ngii-glossary"}


def load_agrovoc(db):
    """Load the AGROVOC concepts whose English preferred label is a term of another source.

    AGROVOC writes countable nouns in the plural (rivers). When only the singular is known, the
    singular goes in `normalized`, the matching form, and the label stays as printed. English
    alternative labels are left out: one entry with several English terms would merge concepts.
    A term known only from LATER_SOURCES, which hold some plurals of their own (fires), is tried last.
    AGROVOC is attach-only, so it is loaded after the sources that start concepts.
    """
    known, later = set(), set()
    for text, source in db.execute(
            "SELECT DISTINCT t.normalized, e.source_id FROM term t JOIN entry e ON e.id = t.entry_id"
            " WHERE t.language = 'en' AND t.term_type = 'term' AND t.status NOT IN ('deprecated', 'superseded')"):
        (later if source in LATER_SOURCES else known).add(text)
    with lzma.open(AGROVOC, "rt", encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    matched = {}
    for row in rows:
        if row["language"] == "en" and row["status"] == "preferred":
            text = normalize(row["label"])
            form = next((f for terms in (known, later) for f in (text, singular(text)) if f in terms), None)
            if form:
                matched[row["id"]] = form
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "agrovoc", "AGROVOC, multilingual thesaurus of the FAO", "https://www.fao.org/agrovoc/",
        "CC BY 3.0 IGO; credit the FAO", "2026-11-26"))
    entries = {}
    for row in rows:
        if row["id"] not in matched or row["language"] == "en" and row["status"] != "preferred":
            continue
        if row["id"] not in entries:
            entries[row["id"]] = db.execute("INSERT INTO entry (source_id, source_key) VALUES ('agrovoc', ?)",
                                            (row["id"],)).lastrowid
        form = matched[row["id"]] if row["language"] == "en" else normalize(row["label"])
        db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                   (entries[row["id"]], row["language"], row["label"], form, row["status"]))


def load_concepts(db, source_id, subjects, labels):
    """Load {key: {language: [(text, status)]}}, one entry per concept.

    A source may file one concept in several lists (evaporite as a commodity and as a rock). Keys
    with the same preferred English label and the same names in at least half of their common
    languages become one entry; the others stay apart, and linking marks them ambiguous.
    """
    groups = defaultdict(list)
    for key in sorted(labels):
        terms = {language: list(items) for language, items in labels[key].items()}
        names = {language: {normalize(text) for text, _ in items} for language, items in terms.items()}
        for other_names, other_terms, _ in groups[min(names["en"])]:
            shared = [l for l in names if l != "en" and l in other_names]
            if 2 * sum(bool(names[l] & other_names[l]) for l in shared) >= len(shared):
                for language, items in terms.items():
                    if language not in other_terms:
                        other_terms[language], other_names[language] = items, names[language]
                break
        else:
            groups[min(names["en"])].append((names, terms, key))
    for group in groups.values():
        for _, terms, key in group:
            entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                               (source_id, key, subjects.get(key))).lastrowid
            db.executemany("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                           [(entry, language, text, normalize(text), status)
                            for language in sorted(terms) for text, status in terms[language]])


INSPIRE_REGISTRY = ROOT / "published" / "inspire-registry" / "inspire_registry.csv.xz"
# Code lists whose values name things. The other lists hold qualifiers (final, estimated, unknown)
# or leave the field (causes of death); their values stay in the published file only.
INSPIRE_VALUE_LISTS = set("""
    AirspaceAreaTypeValue AnthropogenicGeomorphologicFeatureTypeValue AquiferTypeValue BoreholePurposeValue
    BuildingNatureValue CollectionTypeValue ElectricityAppurtenanceTypeValue EndusePotentialValue
    EventEnvironmentValue EventProcessValue ExplorationActivityTypeValue FaultTypeValue FoldProfileTypeValue
    FossilFuelValue GeologicUnitTypeValue HILUCSValue InterpolationMethodValue MappingFrameValue
    MaritimeZoneTypeValue MineralOccurrenceTypeValue MiningActivityTypeValue NaturalGeomorphologicFeatureTypeValue
    NaturalHazardCategoryValue NaturalObjectTypeValue LithologyValue OilGasChemicalsAppurtenanceTypeValue
    ProcessingActivityTypeValue RenewableAndWasteValue ServiceTypeValue SewerAppurtenanceTypeValue
    SoilDerivedObjectParameterNameValue StationTypeValue SurveyTypeValue WaterAppurtenanceTypeValue
    WaterSalinityValue ZoneTypeCode""".split())


def load_inspire_registry(db):
    """Load INSPIRE registry names: feature concepts, code lists, and values of the lists above."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "inspire-registry", "INSPIRE registry, European Commission", "https://inspire.ec.europa.eu/registry",
        "CC BY 4.0; credit the European Commission", "2026-11-28"))
    labels, subjects = defaultdict(lambda: defaultdict(list)), {}
    with lzma.open(INSPIRE_REGISTRY, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            if row["kind"] == "value" and (row["id"].split("/")[1] not in INSPIRE_VALUE_LISTS
                                           or row["id"].endswith("/other")):
                continue
            labels[row["id"]][row["language"]].append((row["label"], "preferred"))
            subjects[row["id"]] = row["kind"]
    load_concepts(db, "inspire-registry", subjects, labels)


CGI = ROOT / "published" / "cgi-vocabularies" / "cgi_labels.csv"


def load_cgi(db):
    """Load CGI geoscience concepts, preferred labels only.

    The alternative labels are weaker: some name a related thing (Chinese 沙, sand, under sandstone).
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "cgi-vocabularies", "CGI geoscience vocabularies, IUGS Commission for Geoscience Information",
        "https://github.com/GeoscienceAustralia/cgi-vocabs", "CC BY 4.0; credit CGI-IUGS", "2026-12-16"))
    labels, subjects = defaultdict(lambda: defaultdict(list)), {}
    for row in read(CGI):
        if row["status"] == "preferred":
            labels[row["id"]][row["language"]].append((row["label"], "preferred"))
            subjects[row["id"]] = row["id"].split("/")[0]
    load_concepts(db, "cgi-vocabularies", subjects, labels)


USGS_IS = ROOT / "published" / "usgs-is-en" / "usgs_is_en.csv"


def load_usgs_is(db):
    """Load the USGS Icelandic-English geoscience pairs as one entry per English term, like LÍSA."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "usgs-is-en", "Icelandic-English glossary of selected geoscience terms, USGS Open-File Report 95-807",
        "https://pubs.usgs.gov/publication/ofr95807", "Public domain in the United States (work of the US government); credit the USGS", "2026-12-16"))
    entries = {}
    for row in read(USGS_IS):
        english = row["english"]
        if english not in entries:
            entries[english] = db.execute("INSERT INTO entry (source_id, source_key) VALUES ('usgs-is-en', ?)",
                                          (english,)).lastrowid
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entries[english], "en", english, normalize(english), "preferred"))
        db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                   (entries[english], "is", row["icelandic"], normalize(row["icelandic"]), row["status"]))


NGII = ROOT / "published" / "ngii-glossary" / "ngii_terms.csv"
LX = ROOT / "published" / "lx-cadastral" / "lx_terms.csv"
ASPRS_AR = ROOT / "published" / "asprs-arabic" / "asprs_ar_terms.csv"


def load_pairs(db, source_id, pairs, language="ko"):
    """Load (English, other language) pairs as one entry per English term, so that synonyms merge no concepts."""
    entries, terms = {}, set()
    for english, other in pairs:
        key = normalize(english)
        if key not in entries:
            entries[key] = db.execute("INSERT INTO entry (source_id, source_key) VALUES (?,?)",
                                      (source_id, english)).lastrowid
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entries[key], "en", english, key, "preferred"))
        if (key, other) not in terms:
            terms.add((key, other))
            db.execute("INSERT INTO term (entry_id, language, text, normalized) VALUES (?,?,?,?)",
                       (entries[key], language, other, normalize(other)))
    return entries


def load_ngii(db):
    """Load the NGII Spatial Information Glossary; abbreviations join the entry of their full form."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "ngii-glossary", "Spatial Information Glossary, National Geographic Information Institute (Korea)",
        "https://kli.korean.go.kr/term/", "KOGL Type 1; credit NGII and the National Institute of Korean Language",
        "2026-12-17"))
    rows = read(NGII)
    entries = load_pairs(db, "ngii-glossary", [
        (row["english"], row["korean"]) for row in rows if row["english_type"] == "term"])
    full_forms = defaultdict(list)
    for row in rows:
        if row["english_type"] == "term":
            full_forms[row["id"]].append(normalize(row["english"]))
    done = set()
    for row in rows:
        if row["english_type"] == "abbreviation" and full_forms[row["id"]]:
            link = (full_forms[row["id"]][0], row["english"])
            if link not in done:
                done.add(link)
                db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type) VALUES (?,?,?,?,?)",
                           (entries[link[0]], "en", link[1], normalize(link[1]), "abbreviation"))


def load_lx(db):
    """Load the LX cadastral pairs whose English is a term of another source (attach-only).

    The file runs some English synonyms together (plumbing arm plumbing fork); those never match.
    """
    known = {row[0] for row in db.execute(
        "SELECT DISTINCT normalized FROM term WHERE language = 'en' AND term_type = 'term'"
        " AND status NOT IN ('deprecated', 'superseded')")}
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "lx-cadastral", "Cadastral glossary, Korea Land and Geospatial Informatix Corporation (LX)",
        "https://www.data.go.kr/data/3049576/fileData.do", "No restriction on use (data.go.kr); credit LX",
        "2026-12-17"))
    load_pairs(db, "lx-cadastral", [
        (row["english"], row["korean"]) for row in read(LX) if normalize(row["english"]) in known])


def load_asprs_ar(db):
    """Load the vetted Arabic terms of the ASPRS glossary for concepts of other sources (attach-only)."""
    known = {row[0] for row in db.execute(
        "SELECT DISTINCT normalized FROM term WHERE language = 'en' AND term_type = 'term'"
        " AND status NOT IN ('deprecated', 'superseded')")}
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "asprs-arabic", "Glossary of the Mapping Sciences, Arabic translation by M. A. Tarabzouni (ASPRS)",
        "https://my.asprs.org/common/Uploaded%20files/Public/Glossary_of_the_Mapping_Sciences_Arabic.pdf",
        "No licence stated; term pairs only, credit M. A. Tarabzouni and ASPRS", "2026-12-16"))
    load_pairs(db, "asprs-arabic", [
        (row["english"], row["arabic"]) for row in read(ASPRS_AR) if normalize(row["english"]) in known], "ar")


EU_ACTS = ROOT / "published" / "eu-acts" / "eu_acts_terms.csv"
TERMCAT = ROOT / "published" / "termcat" / "termcat_terms.csv.xz"


def load_eu_acts(db):
    """Load Maltese and Irish terms defined in EU acts (attach-only), except those marked left_out."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "eu-acts", "Terms defined in EU acts on geodata and space, Maltese and Irish versions",
        "https://eur-lex.europa.eu", "EU legal texts, reuse with acknowledgement (Decision 2011/833/EU); "
        "consolidated texts CC BY 4.0", "2026-12-25"))
    labels = defaultdict(lambda: defaultdict(list))
    for row in read(EU_ACTS):
        if not row["left_out"]:
            key = normalize(row["english"])
            labels[key]["en"] = [(row["english"], "preferred")]
            if normalize(row["term"]) not in {normalize(text) for text, _ in labels[key][row["language"]]}:
                labels[key][row["language"]].append((row["term"], "preferred"))
    load_concepts(db, "eu-acts", {}, labels)


def load_termcat(db):
    """Load TERMCAT entries that have an English term; abbreviations stay in the published file."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "termcat", "TERMCAT, Centre de Terminologia: Geografia física; Meteorologia (Terminologia Oberta)",
        "https://www.termcat.cat/ca/terminologia-oberta", "CC BY 3.0 (HTML edition); credit TERMCAT", "2026-12-26"))
    labels, subjects = defaultdict(lambda: defaultdict(list)), {}
    with lzma.open(TERMCAT, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            if row["kind"] != "abbreviation":
                labels[row["id"]][row["language"]].append((row["term"], row["kind"]))
                subjects[row["id"]] = row["subject"]
    load_concepts(db, "termcat", subjects, {key: terms for key, terms in labels.items() if "en" in terms})


EUROVOC = ROOT / "published" / "eurovoc" / "eurovoc_terms.csv.xz"


def load_eurovoc(db):
    """Load the EuroVoc concepts whose English term is already a term of another source (attach-only)."""
    known = {row[0] for row in db.execute(
        "SELECT DISTINCT normalized FROM term WHERE language = 'en' AND term_type = 'term'"
        " AND status NOT IN ('deprecated', 'superseded')")}
    labels, subjects = defaultdict(lambda: defaultdict(list)), {}
    with lzma.open(EUROVOC, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            labels[row["id"]][row["language"]].append((row["term"], "preferred"))
            subjects[row["id"]] = f"microthesaurus {row['microthesaurus']}"
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "eurovoc", "EuroVoc, Publications Office of the European Union",
        "https://op.europa.eu/en/web/eu-vocabularies/eurovoc",
        "Reuse with acknowledgement (Decision 2011/833/EU)", "2026-09-01"))
    load_concepts(db, "eurovoc", subjects,
                  {key: terms for key, terms in labels.items() if normalize(terms["en"][0][0]) in known})


INSPIRE_REG = ROOT / "published" / "inspire-regulation"


def load_inspire_regulation(db):
    """Load official INSPIRE names: one entry per technical name (HydroNode), all languages."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "inspire-regulation", "Regulation (EU) No 1089/2010 (INSPIRE interoperability), official names",
        "https://eur-lex.europa.eu/eli/reg/2010/1089/oj",
        "EU legal text, reuse with acknowledgement (Decision 2011/833/EU); EEA translations free of copyright",
        "2026-11-13"))
    entries = {}
    for path in sorted(INSPIRE_REG.glob("inspire_reg_*.csv")):
        for row in read(path):
            if row["key"] not in entries:
                entries[row["key"]] = db.execute(
                    "INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                    ("inspire-regulation", row["key"], f"section {row['section']}")).lastrowid
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       (entries[row["key"]], row["language"], row["label"], normalize(row["label"]), "preferred"))


OSM = ROOT / "published" / "osm-tagging-schema" / "osm_terms.csv.xz"
OSM_GEOGRAPHIC = {"natural", "landuse", "landcover", "waterway", "water", "wetland", "place", "boundary", "geological",
                  "glacier", "man_made", "highway", "railway", "aeroway", "building", "power", "barrier", "surface",
                  "crop", "leaf_type", "leaf_cycle", "wood", "tidal", "intermittent"}
ATTACH_ONLY_ENTRIES = set()


def load_osm_schema(db):
    """Load OSM tagging-schema names, one entry per tag key (natural=glacier, surface=asphalt).

    Names are terms (admitted: crowd translations). Preset search terms are loose associations
    (glacier: ice, snow) and are kept as term_type 'search', outside linking and the lexicon.
    Entries outside geographic tag families only attach to concepts other sources start.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "osm-tagging-schema", "OpenStreetMap id-tagging-schema translations",
        "https://github.com/openstreetmap/id-tagging-schema", "ISC; keep the licence notice", "2026-11-13"))
    entries = {}
    with lzma.open(OSM, "rt", encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        key = row["key"]
        if key not in entries:
            family = key.split("=")[0].split("/")[0].split(":")[0]
            entries[key] = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                                      ("osm-tagging-schema", key, row["kind"])).lastrowid
            if family not in OSM_GEOGRAPHIC or key.startswith("field:"):
                ATTACH_ONLY_ENTRIES.add(entries[key])
        db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type, status) VALUES (?,?,?,?,?,?)",
                   (entries[key], row["language"], row["text"], normalize(row["text"]),
                    "search" if row["kind"] == "search" else "term", row["status"]))


INT1 = ROOT / "published" / "int1"


def load_int1(db):
    """Load national INT 1 editions, one entry per INT 1 code (K 20) across editions.

    The extracts are not in the public repository until the publishers confirm the licence
    (published/int1/README.md); without them the build goes on without INT 1. Descriptions of
    more than six words are stored as phrases: they are kept and exported, but not used to link.
    """
    files = sorted(INT1.glob("int1_*.csv"))
    if not files:
        print("INT 1 extracts not found; building without INT 1 (see published/int1/README.md)")
        return
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "int1-national", "INT 1 national editions: Kartverket 2020, Geodatastyrelsen 2022, IHM 2011",
        "https://iho.int/en/standards-and-specifications", "All rights reserved; local use only, not redistributed",
        "2026-11-14"))
    entries, seen = {}, set()
    for path in files:
        edition = path.stem.split("_", 1)[1]
        for row in read(path):
            code = row["int1_code"]
            if code not in entries:
                entries[code] = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                                           ("int1-national", f"int1:{code}", f"S-4 {row['s4']}".strip())).lastrowid
            for language in [c for c in row if c not in ("section", "number", "int1_code", "s4", "page")]:
                text = row[language].strip()
                if not text or (code, language, text.lower()) in seen:
                    continue
                seen.add((code, language, text.lower()))
                status = "preferred" if language != "en" or edition == "no" else "admitted"
                db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type, status)"
                           " VALUES (?,?,?,?,?,?)",
                           (entries[code], language, text, normalize(text),
                            "phrase" if len(text.split()) > 6 else "term", status))


def load_geonorge_resources(db):
    """Load Geonorge interface strings as GUI labels, English source and Bokmål translation."""
    commits = dict(line.split("\t")[:2] for line in
                   (GEONORGE_RESOURCES / "commits.txt").read_text(encoding="utf8").splitlines())
    with lzma.open(GEONORGE_RESOURCES / "geonorge_resources.csv.xz", "rt", encoding="utf8", newline="") as f:
        db.executemany(
            "INSERT OR IGNORE INTO gui_label (application, version, context, source_text, language,"
            " translation, source_normalized, translation_normalized) VALUES (?,?,?,?,?,?,?,?)",
            (("geonorge", commits[r["repository"]], f'{r["repository"]}/{r["file"]}#{r["key"]}',
              r["en"], "nb", r["nb"], normalize_label(r["en"]), normalize_label(r["nb"]))
             for r in csv.DictReader(f)))


ARNASTOFNUN = ROOT / "published" / "arnastofnun-dictionaries" / "dictionaries.tsv.xz"
ARNASTOFNUN_SOURCES = {
    "islex": ("arnastofnun-islex", "ISLEX Icelandic-Scandinavian dictionary (2026-02), Árni Magnússon Institute",
              "http://hdl.handle.net/20.500.12537/376"),
    "french": ("arnastofnun-french", "Icelandic-French dictionary (Lexía), Árni Magnússon Institute",
               "http://hdl.handle.net/20.500.12537/377"),
    "polish": ("arnastofnun-polish", "Icelandic-Polish dictionary, Árni Magnússon Institute",
               "http://hdl.handle.net/20.500.12537/378"),
}
NOTE = re.compile(r"[():;=<>]|^(d'|de |du |des |pour |en |sur |dans |o |w |na |z |do |dla )", re.I)


def arnastofnun_term(row):
    """A target text usable as a term: an Equivalent, or a short <text> without notes."""
    text = row["target"].strip()
    if row["form"] == "Equivalent":
        return text if len(text.split()) <= 6 and not re.search(r"[()<>:;=]", text) else None
    return text if text and len(text.split()) <= 4 and not NOTE.search(text) else None


def load_arnastofnun(db):
    """Load dictionary senses: one entry per (dictionary, entry id, sense path).

    Only Sense units are terms; phrases and example sentences stay in the published file for
    translation training. Returns {entry_id: (lemma, Icelandic gloss, senses of that headword)}.
    """
    senses = defaultdict(lambda: {"terms": defaultdict(list), "lemma": "", "gloss": ""})
    with lzma.open(ARNASTOFNUN, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"):
            if row["unit_type"] != "Sense":
                continue
            term = arnastofnun_term(row)
            if not term:
                continue
            sense = senses[(row["dictionary"], row["entry"], row["unit"])]
            sense["lemma"], sense["gloss"], sense["pos"] = row["lemma"], row["icelandic"], row["pos"]
            if term not in sense["terms"][row["language"]]:
                sense["terms"][row["language"]].append((term, row["form"]))
    for source_id, name, address in ARNASTOFNUN_SOURCES.values():
        db.execute("INSERT INTO source VALUES (?,?,?,?,?)",
                   (source_id, name, address, "CC BY-SA 4.0; credit the Árni Magnússon Institute", "2026-11-12"))
    per_headword = defaultdict(int)  # senses per (dictionary, lemma): homographs are separate entries
    for (dictionary, _, _), sense in senses.items():
        per_headword[(dictionary, normalize(sense["lemma"]))] += 1
    loaded = {}
    for (dictionary, entry, unit), sense in senses.items():
        source_id = ARNASTOFNUN_SOURCES[dictionary][0]
        entry_id = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                              (source_id, f"{entry}/{unit}", sense["pos"])).lastrowid
        db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                   (entry_id, "is", sense["lemma"], normalize(sense["lemma"]), "preferred"))
        for language, terms in sense["terms"].items():
            for text, form in terms:
                db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                           (entry_id, language, text, normalize(text),
                            "preferred" if form == "Equivalent" else "unknown"))
        loaded[entry_id] = (normalize(sense["lemma"]), normalize(sense["gloss"]),
                            per_headword[(dictionary, normalize(sense["lemma"]))])
    return loaded


EN_IS_GLOSSARY = ROOT / "published" / "arnastofnun-en-is-glossary" / "en_is_glossary.tsv.xz"
MIN_SCORE = 0.05


def load_en_is_glossary(db):
    """Load the English-Icelandic glossary 21.09: one entry per English item.

    Its pairs were accepted when valid in any context, so one English word carries several
    senses (layer: lag, varphæna). Pairs scoring under MIN_SCORE English to Icelandic are left
    out; the best-scored Icelandic term is preferred, the others admitted.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "arnastofnun-en-is-glossary", "English-Icelandic/Icelandic-English glossary 21.09, Árni Magnússon Institute",
        "http://hdl.handle.net/20.500.12537/144", "CC BY 4.0; credit the authors and the Árni Magnússon Institute",
        "2026-11-12"))
    pairs = defaultdict(dict)
    with lzma.open(EN_IS_GLOSSARY, "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            english, icelandic = row["english"].strip(), row["icelandic"].strip()
            if not re.search(r"[^\W\d_]", english) or not re.search(r"[^\W\d_]", icelandic):
                continue
            score = float(row["score_en_is"] or 0)
            if score < MIN_SCORE:
                continue
            key = normalize(icelandic)
            items = pairs[english.lower()]
            if key not in items or score > items[key][1]:
                items[key] = (icelandic, score, english)
    for english_key, items in pairs.items():
        ranked = sorted(items.values(), key=lambda item: -item[1])
        english = ranked[0][2]
        entry = db.execute("INSERT INTO entry (source_id, source_key) VALUES (?,?)",
                           ("arnastofnun-en-is-glossary", english_key)).lastrowid
        db.execute("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                   (entry, "en", english, normalize(english), "preferred"))
        for rank, (icelandic, score, _) in enumerate(ranked):
            db.execute("INSERT INTO term (entry_id, language, text, normalized, status, reliability)"
                       " VALUES (?,?,?,?,?,?)",
                       (entry, "is", icelandic, normalize(icelandic), "preferred" if rank == 0 else "admitted",
                        round(score, 3)))


def link_icelandic_pivot(db, loaded):
    """Attach dictionary senses to concepts that hold the same Icelandic term from LÍSA or GEMET.

    Only LÍSA and GEMET terms, curated per concept, are used as the pivot: the English-Icelandic glossary mixes senses under one
    English word, and its Icelandic would carry them into every Nordic language.

    A headword with one sense links directly. With several senses, only a sense whose Icelandic
    gloss is itself an Icelandic term of the concept links (kort, gloss landakort); otherwise
    nothing links, since homonyms bring in unrelated words (lag: layer, song, manner). A concept
    that still receives several senses of one dictionary is marked ambiguous.
    """
    icelandic = defaultdict(set)
    for concept_id, normalized in db.execute(
            "SELECT ce.concept_id, t.normalized FROM concept_entry ce JOIN term t ON t.entry_id = ce.entry_id"
            " JOIN entry e ON e.id = ce.entry_id WHERE t.language = 'is' AND e.source_id IN ('lisa-glossary', 'gemet')"):
        icelandic[normalized].add(concept_id)
    concept_terms = defaultdict(set)
    for normalized, concepts in icelandic.items():
        for concept_id in concepts:
            concept_terms[concept_id].add(normalized)
    by_headword = defaultdict(list)
    for entry_id, (lemma, gloss, count) in loaded.items():
        by_headword[lemma].append((entry_id, gloss, count))
    links, ambiguous = [], set()
    for lemma, entries in by_headword.items():
        for concept_id in icelandic.get(lemma, ()):
            terms = concept_terms[concept_id]
            if all(count == 1 for _, _, count in entries):
                chosen = entries
            else:
                chosen = [e for e in entries if e[2] == 1 or any(g.strip() in terms for g in e[1].split("|"))]
            links += [(concept_id, entry_id) for entry_id, _, _ in chosen]
    db.executemany("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'icelandic-pivot')",
                   links)
    per_source = defaultdict(int)
    sources = dict(db.execute("SELECT id, source_id FROM entry WHERE source_id LIKE 'arnastofnun-%'"))
    for concept_id, entry_id in set(links):
        per_source[(concept_id, sources[entry_id])] += 1
    ambiguous |= {c for (c, _), n in per_source.items() if n > 1}
    db.executemany("UPDATE concept SET ambiguous = 1 WHERE id = ?", [(c,) for c in ambiguous])
    return len(links), len({c for c, _ in links}), len(ambiguous)


def read(path):
    with open(path, encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def mlgt_status(row):
    if row["entry_status"] == "superseded":
        return "superseded"
    return "preferred" if row["normative_status"] == "preferred" else "unknown"


def load(db, source_id, name, address, licence, retrieved, rows, key, subject, status, reliability):
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)",
               (source_id, name, address, licence, retrieved))
    entries = {}
    for row in rows:
        source_key = row[key]
        if source_key not in entries:
            entries[source_key] = db.execute(
                "INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                (source_id, source_key, row[subject]),
            ).lastrowid
        db.execute(
            "INSERT INTO term (entry_id, language, text, normalized, term_type, status, reliability)"
            " VALUES (?,?,?,?,?,?,?)",
            (entries[source_key], row["language"], row["term"], normalize(row["term"]),
             TERM_TYPES.get(row["term_type"], "term"), status(row),
             row[reliability] if reliability else None),
        )


ATTACH_ONLY = {"arnastofnun-en-is-glossary", "agrovoc", "eurovoc", "lx-cadastral", "asprs-arabic", "eu-acts"}


def link_exact_english(db):
    """Group entries sharing a current English term, using union-find."""
    parent = {}

    def find(item):
        parent.setdefault(item, item)
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    labels = {}
    rows = db.execute(
        "SELECT entry_id, normalized, text FROM term WHERE language = 'en' AND term_type = 'term'"
        " AND status NOT IN ('deprecated', 'superseded') ORDER BY id"
    ).fetchall()
    by_term = defaultdict(list)
    for entry_id, normalized, text in rows:
        by_term[normalized].append(entry_id)
        labels.setdefault(entry_id, text)
    for entries in by_term.values():
        for other in entries[1:]:
            parent[find(entries[0])] = find(other)
        find(entries[0])

    groups = defaultdict(list)
    for entry_id in parent:
        groups[find(entry_id)].append(entry_id)
    sources = dict(db.execute("SELECT id, source_id FROM entry"))
    for members in groups.values():
        if all(sources[entry_id] in ATTACH_ONLY or entry_id in ATTACH_ONLY_ENTRIES for entry_id in members):
            continue  # general vocabulary: joins concepts of other sources, never starts one
        counts = defaultdict(int)
        for entry_id in members:
            counts[sources[entry_id]] += 1
        ambiguous = int(any(count > 1 for count in counts.values()))
        concept = db.execute(
            "INSERT INTO concept (label, ambiguous) VALUES (?,?)",
            (labels[min(members)], ambiguous),
        ).lastrowid
        db.executemany(
            "INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
            [(concept, entry_id) for entry_id in members],
        )


def alike(names, others):
    """Do two sets of names in one language hold the same or a similar name?"""
    names, others = ({normalize_label(name) for name in group} for group in (names, others))
    return any(a == b or {w for w in a.split() if len(w) > 4} & {w for w in b.split() if len(w) > 4}
               or SequenceMatcher(None, a, b).ratio() >= 0.75 for a in names for b in others)


# TERMCAT entries whose English term names another thing in the glossary, found by reading the 227 links that no
# other language confirmed (2026-12-28): key is a small island, not a map legend; slump a landslide, not
# the concrete test. Without an agreeing name in another language they start their own concept.
TERMCAT_OTHER_SENSE = {f"geografia-fisica/{n}" for n in (
    43, 158, 214, 221, 243, 284, 416, 455, 529, 585, 640, 648, 698, 723, 778, 1151, 1402, 1435, 1503, 1574, 1579,
    1580, 1641, 1646, 1711, 1712, 1723,
    1735)} | {f"meteorologia/{n}" for n in (8, 99, 208)}


def link_termcat(db):
    """Attach each TERMCAT entry to one concept with the same English term, or start a concept for it.

    TERMCAT gives several English synonyms per entry (source, spring). Linking on all of them would join
    concepts that other sources keep apart, so an entry goes to a single concept: the one whose names agree in
    most other languages. If names can be compared in two or more languages and none agree, it is another sense.
    A concept takes one entry, the best match; the others start their own, marked ambiguous.
    """
    source = dict(db.execute("SELECT id, source_id FROM entry"))
    concept_of = defaultdict(list)
    for concept, entry in db.execute("SELECT concept_id, entry_id FROM concept_entry"):
        concept_of[entry].append(concept)
    names, by_english, order = defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(list)
    for entry, language, text, normalized in db.execute(
            "SELECT entry_id, language, text, normalized FROM term WHERE term_type = 'term'"
            " AND status NOT IN ('deprecated', 'superseded') ORDER BY id"):
        if source[entry] == "termcat":
            order[entry].append((language, text, normalized))
        for concept in concept_of[entry]:
            names[concept][language].add(text)
            if language == "en":
                by_english[normalized].add(concept)
    keys = dict(db.execute("SELECT id, source_key FROM entry WHERE source_id = 'termcat'"))
    choices, shared = [], defaultdict(int)
    for entry, terms in order.items():
        own = defaultdict(set)
        for language, text, _ in terms:
            own[language].add(text)
        english = [normalized for language, _, normalized in terms if language == "en"]
        for normalized in set(english):
            shared[normalized] += 1
        for position, normalized in enumerate(english):
            for concept in by_english[normalized]:
                compared = [l for l in own if l != "en" and l in names[concept]]
                agreeing = sum(alike(own[l], names[concept][l]) for l in compared)
                if agreeing or len(compared) < 2 and keys[entry] not in TERMCAT_OTHER_SENSE:
                    choices.append((-agreeing, position, entry, concept))
    attached, taken = {}, set()
    for _, _, entry, concept in sorted(choices):
        if entry not in attached and concept not in taken:
            attached[entry] = concept
            taken.add(concept)
    homonyms = 0
    for entry, terms in order.items():
        concept = attached.get(entry)
        if concept is None:
            english = [(text, normalized) for language, text, normalized in terms if language == "en"]
            homonym = any(by_english[n] or shared[n] > 1 for _, n in english)
            homonyms += homonym
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (english[0][0], int(homonym))).lastrowid
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
                   (concept, entry))
    return len(attached), len(order) - len(attached), homonyms


LANDSLIDES_NO = ROOT / "published" / "landslide-terms-no" / "landslide_terms.csv"
# Concepts of the article that match a TERMCAT entry in sense. Its debris avalanche does not: in Catalan
# and Spanish that is an avalanche of rock.
LANDSLIDE_LINKS = {"3": "geografia-fisica/698", "6": "geografia-fisica/426"}


def load_landslides_no(db):
    """Load the landslide terms proposed for Norwegian, linked by hand (LANDSLIDE_LINKS) or as own concepts."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "landslide-terms-no", "Bondevik & Rüther 2025, new terms for debris slides, avalanches, flows and floods",
        "https://dx.doi.org/10.17850/njgsp3-1", "CC BY 4.0; credit the authors and the journal", "2026-12-28"))
    concepts = defaultdict(list)
    for row in read(LANDSLIDES_NO):
        if row["status"] != "unused":
            concepts[row["concept"]].append(row)
    for key, rows in concepts.items():
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("landslide-terms-no", key, "landslides")).lastrowid
        english = [row["term"] for row in rows if row["language"] == "en"]
        homonym = db.execute(
            "SELECT 1 FROM term t JOIN entry e ON e.id = t.entry_id WHERE t.language = 'en' AND t.normalized = ?"
            " AND t.term_type = 'term' AND e.source_id != 'landslide-terms-no'", (normalize(english[0]),)).fetchone()
        for row in rows:
            search = row["status"] == "search"
            db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type, status)"
                       " VALUES (?,?,?,?,?,?)", (entry, row["language"], row["term"], normalize(row["term"]),
                                                 "search" if search else "term",
                                                 "unknown" if search else row["status"]))
        if key in LANDSLIDE_LINKS:
            concept, = db.execute(
                "SELECT ce.concept_id FROM entry e JOIN concept_entry ce ON ce.entry_id = e.id"
                " WHERE e.source_id = 'termcat' AND e.source_key = ?", (LANDSLIDE_LINKS[key],)).fetchone()
        else:
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (english[0], int(bool(homonym)))).lastrowid
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'manual')", (concept, entry))


CAUVIN = ROOT / "published" / "cybergeo-cartography" / "cartography_terms.csv"
CAUVIN_ADDRESS = "https://doi.org/10.7910/DVN/KGZTIT"
# Lines of the glossary read by hand on 2026-12-30. SAME: the concept's French name differs but the sense is the
# same (tablette, table à numériser). OTHER: the concept has no French name and is something else (tie, dressing).
CAUVIN_SAME = {41, 94, 104, 127, 216, 275, 299, 300, 338, 351, 361, 373, 376, 397, 424, 440, 444, 445, 455, 456}
CAUVIN_OTHER = {210, 237, 422, 443, 463}


def load_cauvin(db):
    """Load Colette Cauvin-Reymond's French-English glossary and link each line to one concept, or start one."""
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "cybergeo-cartography", "Bilingual glossary for cartography, Colette Cauvin-Reymond (CybergeoNet)",
        CAUVIN_ADDRESS, "CC BY 4.0; credit the author and Cybergeo", "2026-12-30"))
    names, by_english, size = defaultdict(set), defaultdict(set), defaultdict(int)
    for concept, language, text, normalized in db.execute(
            "SELECT ce.concept_id, t.language, t.text, t.normalized FROM term t"
            " JOIN concept_entry ce ON ce.entry_id = t.entry_id"
            " WHERE t.term_type = 'term' AND t.language IN ('en', 'fr')"):
        size[concept] += 1
        if language == "en":
            by_english[normalized].add(concept)
        else:
            names[concept].add(text)
    lines = [row for row in read(CAUVIN) if not row["left_out"]]
    shared = defaultdict(int)
    for row in lines:
        for text in row["en"].split(" | "):
            shared[normalize(text)] += 1
    attached = 0
    for row in lines:
        line, french, english = int(row["line"]), row["fr"].split(" | "), row["en"].split(" | ")
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)", (
            "cybergeo-cartography", row["line"], "cartography" + (row["context"] and ": " + row["context"]))).lastrowid
        for language, texts in (("fr", french), ("en", english)):
            for text in texts:
                db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type) VALUES (?,?,?,?,?)", (
                    entry, language, text, normalize(text), "abbreviation" if text.isupper() else "term"))
        if row["comment"]:
            db.execute("INSERT INTO note (entry_id, kind, language, text, address) VALUES (?,'usage','fr',?,?)",
                       (entry, row["comment"], CAUVIN_ADDRESS))
        choices = []
        for position, text in enumerate(english):
            for concept in by_english[normalize(text)]:
                agrees = bool(names[concept]) and alike(french, names[concept])
                if agrees or line in CAUVIN_SAME or not names[concept] and line not in CAUVIN_OTHER:
                    choices.append((not agrees, position, -size[concept], concept))
        if choices:
            concept = min(choices)[-1]
            attached += 1
        else:
            homonym = any(by_english[normalize(text)] or shared[normalize(text)] > 1 for text in english)
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (english[0], int(homonym))).lastrowid
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
                   (concept, entry))
    return attached, len(lines) - attached


CFC = ROOT / "published" / "cfc-glossaire" / "cfc_definitions.csv"
# Definitions whose French term names something else in the glossary, found by reading the 116 links
# (2026-12-30): a compass rose is not the flower, nor an écart (outlying hamlet) a deviation.
CFC_OTHER_SENSE = {f"{term}#1" for term in (
    "calage", "carte magnétique", "cartographie", "creux", "espacement", "feuillet", "index", "isarithme", "isoplèthe",
    "latitude astronomique", "plan", "pli", "préparateur", "publication", "pôle", "représentation", "rose",
    "réfection", "saumon", "schéma", "scène", "segment", "système de référence", "valeur", "écart", "îlot")}


def load_cfc(db):
    """Load the French definitions of the Comité français de cartographie.

    They have no English, so an entry joins a concept only if a single concept has its French name and the
    CFC gives the term one sense. The others stay unlinked: kept with their definition, not exported.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "cfc-glossaire", "Glossaire de cartographie, Comité français de cartographie (1990), as given to Wiktionary",
        "https://fr.wiktionary.org/wiki/Projet:Importation_du_lexique_du_Comité_français_de_cartographie",
        "CC BY-SA 4.0; credit the Comité français de cartographie and the Wiktionary contributors", "2026-12-30"))
    by_french = defaultdict(set)
    for concept, normalized in db.execute(
            "SELECT ce.concept_id, t.normalized FROM term t JOIN concept_entry ce ON ce.entry_id = t.entry_id"
            " WHERE t.term_type = 'term' AND t.language = 'fr'"):
        by_french[normalized].add(concept)
    rows = read(CFC)
    senses = Counter(row["fr"] for row in rows)
    linked = 0
    for row in rows:
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("cfc-glossaire", row["key"], "cartography")).lastrowid
        db.execute("INSERT INTO term (entry_id, language, text, normalized) VALUES (?,'fr',?,?)",
                   (entry, row["fr"], normalize(row["fr"])))
        db.execute("INSERT INTO note (entry_id, kind, language, text, address) VALUES (?,'definition','fr',?,?)",
                   (entry, row["definition"], row["source_address"]))
        concepts = by_french[normalize(row["fr"])]
        if len(concepts) == 1 and senses[row["fr"]] == 1 and row["key"] not in CFC_OTHER_SENSE:
            db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'french-exact')",
                       (*concepts, entry))
            linked += 1
    return linked, len(rows) - linked


GEOINFORMATICS_SL = ROOT / "published" / "geoinformatics-sl" / "geoinformatics_terms.csv"
GEOINFORMATICS_SL_ADDRESS = "https://podatki.gov.si/dataset/vecjezicni-slovar-za-podrocje-geoinformatike-studija"
# Senses whose English name means something else in the glossary, found by reading all 134 candidate links
# (2026-12-30): nivelir is the surveying level, not a storey; prostor is not outer space; mejnik is a boundary
# stone, not a landmark; topografski popravki correct an image for relief, not a gravity measurement.
GEOINFORMATICS_SL_OTHER = {
    "indeks#1", "kompozit#1", "mejnik#1", "nivelir#1", "prostor#1", "prostor#2",
    "topografski popravki#1", "zemljišče#1", "čas ponovnega obiska#1"}
# Same concept under another English name or spelling, read by hand among those with the same Slovenian or German name.
GEOINFORMATICS_SL_SAME = {
    "aritmetično središče#1": "mean center", "geoinformatika#1": "geo-informatics",
    "kartografski znak#1": "cartographic symbols", "kataster#1": "cadastre", "nitni križ#1": "crosshair",
    "nivelman#1": "topographical levelling", "parametri zunanje orientacije#1": "exterior orientation parameter",
    "spektralni pas#1": "spectral band", "stereopar#1": "stereo pair",
    "zemljiški kataster#1": "land and property register", "časovni prostorski podatek#1": "spatio temporal data"}


def load_geoinformatics_sl(db):
    """Load the Slovenian geoinformatics dictionary (sl, en, de) and link each sense to one concept, or start one.

    Among concepts with the same English name, one whose Slovenian or German name agrees comes first. Senses
    of a term with the same English names share a concept: the names do not tell them apart.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "geoinformatics-sl", "Večjezični slovar za področje geoinformatike (V2-2133), UL FGG and ZRC SAZU, 2023",
        GEOINFORMATICS_SL_ADDRESS, "CC BY 4.0; credit the authors and Geodetska uprava RS", "2026-12-30"))
    names, by_english, size = defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(int)
    for concept, language, text, normalized in db.execute(
            "SELECT ce.concept_id, t.language, t.text, t.normalized FROM term t"
            " JOIN concept_entry ce ON ce.entry_id = t.entry_id"
            " WHERE t.term_type = 'term' AND t.language IN ('en', 'sl', 'de')"):
        size[concept] += 1
        if language == "en":
            by_english[normalized].add(concept)
        else:
            names[language][concept].add(text)
    own, shared = {}, defaultdict(set)
    rows = read(GEOINFORMATICS_SL)
    for row in rows:
        for text in filter(None, row["en"].split(" | ")):
            shared[normalize(text)].add(row["sl"])
    attached = unlinked = 0
    for row in rows:
        slovenian = [row["sl"], *filter(None, row["synonyms"].split(" | "))]
        english, german = (list(filter(None, row[language].split(" | "))) for language in ("en", "de"))
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("geoinformatics-sl", row["key"], "geoinformatics")).lastrowid
        for language, texts in (("sl", slovenian), ("en", english), ("de", german)):
            for position, text in enumerate(texts):
                status = "unknown" if language != "sl" else "admitted" if position else "preferred"
                db.execute("INSERT INTO term (entry_id, language, text, normalized, term_type, status)"
                           " VALUES (?,?,?,?,?,?)", (entry, language, text, normalize(text),
                                                     "abbreviation" if text.isupper() else "term", status))
        db.execute("INSERT INTO note (entry_id, kind, language, text, address) VALUES (?,'definition','sl',?,?)",
                   (entry, row["definition"], GEOINFORMATICS_SL_ADDRESS))
        if not english and not german:
            unlinked += 1
            continue
        choices = []
        if row["key"] not in GEOINFORMATICS_SL_OTHER:
            same = GEOINFORMATICS_SL_SAME.get(row["key"])
            for position, text in enumerate([same] if same else english):
                for concept in by_english[normalize(text)]:
                    agrees = any(names[language][concept] and alike(texts, names[language][concept])
                                 for language, texts in (("sl", slovenian), ("de", german)))
                    choices.append((not agrees, position, -size[concept], concept))
        if choices:
            concept = min(choices)[-1]
            attached += 1
        elif (row["sl"], row["en"]) in own:
            concept = own[row["sl"], row["en"]]
        else:
            homonym = any(by_english[normalize(text)] or len(shared[normalize(text)]) > 1 for text in english)
            label = next((text for text in english if not text.isupper()), row["sl"])
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)", (label, int(homonym))).lastrowid
            own[row["sl"], row["en"]] = concept
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
                   (concept, entry))
    return attached, len(own), unlinked


# The Estonian termbases of Sõnaveeb: registry id, name, address, subject.
EKILEX = [
    ("geoinformaatika-et", "Geoinformaatika. Eesti Keele Instituut, Sõnaveeb 2026", "https://sonaveeb.ee/ds/geoinf",
     "geoinformatics"),
    ("kaugseire-et", "Kaugseire terminibaas. Eesti Keele Instituut, Sõnaveeb 2026", "https://sonaveeb.ee/ds/kas",
     "remote sensing"),
    ("geomorfoloogia-et", "Geomorfoloogia terminibaas. Eesti Keele Instituut, Sõnaveeb 2026", "https://sonaveeb.ee/ds/gmt",
     "geomorphology"),
    ("planeerimine-et", "Ruumilise keskkonna planeerimise terminibaas. Eesti Keele Instituut, Sõnaveeb 2026",
     "https://sonaveeb.ee/ds/plan", "spatial planning"),
    ("limnoloogia-et", "Limnoloogia sõnastik. Eesti Keele Instituut, Sõnaveeb 2026", "https://sonaveeb.ee/ds/lim",
     "limnology"),
    ("ats-lexicon", "ATS Lexicon. Secretariat of the Antarctic Treaty", "https://vocabularyserver.com/ats/lexicon/en/",
     "polar regions"),
    ("oceans-vocabulary", "Vocabulaire des océans. DGLFLF and Realiter, 2026",
     "https://www.culture.fr/franceterme/Nos-publications/Vocabulaire-des-oceans", "oceans"),
    ("meteoroloogia-et", "Meteoroloogia ja klimatoloogia terminibaas. Eesti Keele Instituut, Sõnaveeb 2026",
     "https://sonaveeb.ee/ds/mtkl", "meteorology")]
# Licence and date of those that do not come from Sõnaveeb.
EKILEX_CREDIT = {
    "ats-lexicon": ("CC BY 4.0; credit the Secretariat of the Antarctic Treaty and state changes", "2027-01-02"),
    "oceans-vocabulary": ("Licence Ouverte 2.0; credit the DGLFLF and Realiter, with the date", "2027-01-02")}
# Ekilex concepts whose English name means something else in the glossary, found by reading all 452 candidate links of the first four
# termbases, and for limnology the 277 that fewer than two other languages confirmed
# (2027-01-01): a table is not furniture, a spline no cord clamp, sill and drift and range are terms of kriging.
EKILEX_OTHER = {
    1143758, 1143866, 1144044, 1144053, 1144164, 1144185, 1144205, 1144217, 1144365, 1144411, 1144457, 1144484,
    1144508, 1144727, 1144755, 1144786, 1144819, 1144832, 1144837, 1144891, 1144899, 1144982, 1158210, 1185926,
    464253, 464254, 464255, 464261, 464283, 464291, 464317, 464355, 464361, 464365, 464374, 464378,
    525112, 580846, 583655, 634286, 656374, 1201748,
    458508, 458537, 458587, 458657, 458753, 458784, 458786, 459392, 459447, 459537, 634554, 635284, 641613, 643065,
    646031, 1127919, 1130460, 1138191,
    # ATS Lexicon: the igneous dyke and sill, the ice hummock, the ice stream
    1010, 1498, 1547, 2611,
    # Meteorology: the season spring, a shower of rain, a degree, buoyancy, a col and a ridge of pressure, a break in
    # clouds, winds that flow together
    511279, 511357, 511477, 512196, 512918, 513102, 513713, 517072, 517383, 519751, 520486, 522590, 523784, 524219,
    524229, 524286, 656592, 1200106,
    # Vocabulaire des océans: a fascine fence, venting of cargo tanks, dumping at sea, a closed fishing area, a fishery
    # survey, a fish stock, the minimum size of a catch, fishing gear
    "A-46", "C-42", "C-43", "D-23", "D-27", "D-28", "D-34", "D-40"}
# Left in the published file: social mobility, crime and poverty, which are not about space; an entry without an
# Estonian name; and translations that do not fit (veekogude maa, land under water, as "adjacent land areas").
EKILEX_SKIP = {
    525146, 580844, 580845, 583631, 583632, 583634, 583639, 583641, 583644, 583647, 583649, 583667, 583668, 583669, 583670,
    583671, 583672, 616012, 616015, 616016, 616017, 616018, 616020, 616026, 616027, 616604, 616605, 634284, 1127304,
    # Limnology: verbs, adjectives and names that link to another sense (buoyancy, a diver's jacket) and add little.
    458494, 458732, 458774, 458911, 458925, 459237, 459448, 459475, 459509, 459612, 584275, 617104, 631508, 631669,
    636500, 636517, 640369, 641906, 644559, 1121680, 1123216, 1123808, 1125153, 1125285, 1126196, 1126580, 1127143,
    1130433, 1130565, 1130729, 1130736, 1140945, 1145791, 1146946, 1149066, 1149686, 1151642, 1152727, 1155167,
    # Meteorology: words of everyday use (cover, rate, scale) that link to another sense
    510397, 510705, 510804, 511135, 511604, 511607, 511613, 511704, 511769, 512303, 512504, 512568, 512618, 512619,
    512868, 512882, 512885, 513100, 513127, 513190, 513230, 513247, 513339, 513346, 513389, 513394, 513628, 513674,
    513685, 513706, 513777, 513786, 513788, 513828, 513872, 513899, 513900, 513907, 513948, 513956, 513967, 514071,
    514084, 514160, 514308, 514599, 514667, 514814, 514824, 514825, 514835, 514838, 514845, 514850, 514924, 514927,
    514957, 514960, 515032, 515033, 515117, 515170, 515200, 515230, 515436, 515447, 515518, 515614, 515626, 515694,
    516201, 516267, 516293, 516462, 516463, 516509, 516567, 516724, 516750, 516787, 516800, 516805, 516806, 516818,
    516831, 516842, 516922, 516926, 516933, 516934, 516966, 517054, 517157, 517299, 517554, 517585, 517588, 517631,
    517833, 517837, 517963, 517971, 518232, 518357, 518415, 518440, 518452, 518581, 518661, 518675, 518742, 518754,
    518998, 519214, 519339, 519340, 519353, 519354, 519418, 519428, 519429, 519448, 519458, 519592, 519647, 519648,
    519725, 519952, 520047, 520051, 520066, 520067, 520132, 520227, 520229, 520302, 520365, 520369, 520405, 520406,
    520891, 520892, 520893, 520927, 520936, 520937, 520938, 520953, 520970, 520999, 521006, 521048, 521049, 521064,
    521065, 521066, 521075, 521078, 521099, 521126, 521158, 521165, 521166, 521167, 521171, 521173, 521216, 521247,
    521255, 521256, 521273, 521293, 521301, 521382, 521538, 521569, 521741, 521750, 521762, 521825, 521828, 521830,
    522215, 522400, 522585, 522703, 522767, 522810, 522983, 523167, 523171, 523175, 523177, 523198, 523556, 523610,
    523719, 523723, 523801, 523849, 523855, 523866, 523867, 523880, 523912, 523989, 524144, 524267, 524274, 524279,
    524281, 524307, 524386, 524387, 524510, 524560, 524645, 524882, 1123288, 1187689}
# Same concept under another English name or spelling, or a better one among several with that name,
# or the source and key of an entry to join.
EKILEX_SAME = {
    "A-19": "barrier beach", "A-25": "shoreline", "B-25": "crustacean", "B-39": "prairie of algae", "B-41": "sea grass bed",
    "C-17": "sea level rise", "D-05": "electrofishing", "D-09": "coastal fishing", "D-10": "open sea fishing",
    "E-19": "thermal sea power",
    # Meteorology: plural or spelling only
    509895: "convective cloud", 509963: "lightray", 511389: "low pressure area", 511685: "Automatic Weather Stations",
    512823: "cloud symbol", 512923: "cold air pool", 513852: "dewgauge", 513860: "depression of the dew point",
    514130: "dry adiabatic lapse rate", 514578: "E region", 516115: "high cloud", 516860: "low cloud",
    517037: "ionospheric tide", 518471: "middle cloud", 518713: "Monte Carlo method", 518730: "moving average",
    518869: "near-infrared radiation", 518926: "balancemeter", 518988: "noctilucent cloud", 519723: "pH",
    520645: "radiation belt", 521313: "anti-trades", 521531: "saturation adiabatic lapse rate", 522242: "snowgauge",
    522971: "subtropical high pressure belt", 523057: "super-adiabatic lapse rate", 523731: "tipping-bucket raingauge",
    523825: "trade-winds front", 523919: "treeline",
    # ATS Lexicon, whose term numbers stay below 3,300
    917: "ozone layer depletion", 1023: ("ngii-glossary", "echo sounder"), 1043: "electronic navigational chart",
    1363: "great circle", 1375: "ground truth", 1455: "highest astronomical tide", 1509: "hydrographic surveying",
    1708: "katabatic wind", 1956: ("snorre", "7037"), 2015: "neap tide", 2166: "patterned ground",
    2330: "radiation flux", 2472: "sandwaves", 2479: "sastruga", 2529: "sea bed mining", 2619: "greenhouse gas sink",
    2733: "spring tide", 2897: "tidal current", 2898: "tide gauge", 2961: "tsunami", 2997: "ultraviolet radiation",
    3030: "volcanic bomb", 3034: "volcanic rock", 3110: "wind wave",
    1130028: ("termcat", "geografia-fisica/545"),
    458416: "karst water", 458422: "groundwater table", 458464: "flood deposit", 458516: "traffic on water",
    458583: "diffuse source", 458618: "natural water", 458676: "retarding basin", 458690: "groundwater resource",
    458693: "whirl", 458752: "vertical erosion", 458936: "salt water intrusion", 458975: ("ngii-glossary",
    "echo sounder"), 459130: ("termcat", "geografia-fisica/1514"), 459450: "biogenic sediment",
    459461: "current velocity", 459531: ("termcat", "geografia-fisica/334"), 549615: "oil spill",
    550674: "floodplain valley", 580057: "commercial fishery", 615322: "degree day", 616005: "stemflow",
    616477: "atmospheric humidity", 631503: "water withdrawal", 631709: "subsurface water",
    631832: "deluvial cover", 636234: "interstadial", 639982: "condition of groundwater", 642095: "erosion control",
    646407: "raw sewage", 657997: "piezometric levels", 1138626: ("geomorfoloogia-et", "464361"),
    1146659: "nutrient balance",
    583638: "urban sprawl", 634272: "foot path", 634279: "motorway", 634283: "primary road", 634289: "road",
    1152603: "rural settlement", 1201788: "ecosystem services",
    464257: "glacial stria", 464271: "beach cusp", 464276: ('termcat', 'geografia-fisica/545'), 464299: ("termframe-karst", "A2.0046"),
    464300: "peat bog", 464309: "pingo", 464330: "ventifact", 464367: "river valley",
    629388: "interferometric synthetic aperture radar", 629389: "radar satellite", 629391: "synthetic aperture radar",
    646434: "near real-time data",
    1143591: "time distance", 1143646: "azimuth", 1143651: "location based service", 1143845: "brightness",
    1143984: "statistical map", 1144011: "map layer", 1144071: "coordinate", 1144072: "coordinate geometry (COGO)",
    1144177: "local operator", 1144257: "universal transverse Mercator (UTM)", 1144258: "nautical chart",
    1144410: "spatial relationship", 1144426: "principal component analysis", 1144459: "median centre",
    1144470: "polar coordinate", 1144597: "spatial data set", 1144601: "spatial data model", 1144654: "isobath",
    1144657: "run length encoding", 1144666: "semi variance", 1144667: "semi variogram", 1144751: "relative coordinate",
    1144836: "thiessen polygon", 1144851: "place name", 1144862: "gnomonic projection", 1144997: "colour composite",
    1145001: "colour palette", 1145002: "colour ramp", 1145025: "one to many relationship",
    1148987: "relative location", 1185700: "triangulated irregular network", 1200231: "factor analysis"}


def load_ekilex(db, source, name, address, subject):
    """Load a termbase of Sõnaveeb, the ATS Lexicon or the Vocabulaire des océans, and link each concept to one of ours, or start one.

    Among concepts with the same English name, the one whose names agree in most other languages comes first.
    Where chosen.csv lists the concepts worth adding, another one that matches nothing stays in the published file.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        source, name, address, *EKILEX_CREDIT.get(source, (
            "CC BY 4.0; credit Eesti Keele Instituut, Sõnaveeb and the termbase, and state changes", "2027-01-01"))))
    number = lambda key: int(key) if key.isdigit() else key
    known, by_english, size = defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(int)
    for concept, language, text, normalized in db.execute(
            "SELECT ce.concept_id, t.language, t.text, t.normalized FROM term t"
            " JOIN concept_entry ce ON ce.entry_id = t.entry_id"
            " WHERE t.term_type = 'term' AND t.language IN ('en', 'et', 'de', 'fr', 'es', 'ru', 'it', 'ca', 'pt', 'ro')"):
        size[concept] += language in ("en", "et")
        if language == "en":
            by_english[normalized].add(concept)
        else:
            known[concept][language].add(text)
    chosen = ROOT / "published" / source / "chosen.csv"
    chosen = {number(row["key"]) for row in read(chosen)} if chosen.exists() else None
    entries = defaultdict(list)
    for row in read(ROOT / "published" / source / "terms.csv"):
        if number(row["key"]) not in EKILEX_SKIP and row["language"] != "gl":  # Galician stays in the published file
            entries[number(row["key"])].append(row)
    shared = Counter(name for rows in entries.values()
                     for name in {normalize(r["text"]) for r in rows if r["language"] == "en"})
    entry_of, attached, own, unlinked = {}, 0, 0, 0
    for key, rows in entries.items():
        names = defaultdict(set)
        for row in rows:
            if row["language"] != "en":
                names[row["language"]].add(row["text"])
        english = [r["text"] for r in rows if r["language"] == "en" and r["type"] == "term"]
        same = EKILEX_SAME.get(key)
        if isinstance(same, tuple):
            choices = db.execute("SELECT ce.concept_id FROM concept_entry ce JOIN entry e ON e.id = ce.entry_id"
                                 " WHERE e.source_id = ? AND e.source_key = ?", same).fetchall()
        else:
            choices = [] if key in EKILEX_OTHER else [
                (-sum(alike(names[l], known[concept][l]) for l in names if known[concept].get(l)), position,
                 -size[concept], concept)
                for position, text in enumerate([same] if same else english)
                for concept in by_english[normalize(text)]]
        if same and not choices:
            # The public copy lacks the MLGT and INT 1, and the concepts only they name: start one of our own there.
            if MLGT.exists() and any(INT1.glob("int1_*.csv")):
                raise SystemExit(f"{source} {key}: no concept named {same}")
            print(f"{source} {key}: no concept named {same} in this build; starting one")
        if chosen is not None and not choices and key not in chosen:
            unlinked += 1
            continue
        entry = entry_of[key] = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                                           (source, str(key), subject)).lastrowid
        db.executemany("INSERT INTO term (entry_id, language, text, normalized, term_type, status) VALUES (?,?,?,?,?,?)",
                       [(entry, r["language"], r["text"], normalize(r["text"]), r["type"], r["status"]) for r in rows])
        if choices:
            concept = min(choices)[-1]
            attached += 1
        elif english:
            homonym = any(by_english[normalize(text)] or shared[normalize(text)] > 1 for text in english)
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (english[0], int(homonym))).lastrowid
            own += 1
        else:
            unlinked += 1
            continue
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
                   (concept, entry))
    definitions = ROOT / "published" / source / "definitions.csv"
    db.executemany("INSERT INTO note (entry_id, kind, language, text, address) VALUES (?,'definition',?,?,?)",
                   [(entry_of[number(r["key"])], r["language"], r["text"], address)
                    for r in (read(definitions) if definitions.exists() else ())
                    if r["text"] and number(r["key"]) in entry_of])
    return attached, own, unlinked


TERMFRAME = ROOT / "published" / "termframe-karst" / "terms.csv"
# TermFrame concepts whose English name means something else in the glossary, found by reading the 33 concepts with a
# candidate link (2027-01-01): a tool, a hole in a river bed, parts of a building. SAME names the entry to join.
TERMFRAME_OTHER = {"A1.0003", "A2.0005", "A2.0046", "A2.0047"}
TERMFRAME_SAME = {"A2.0068": ("termcat", "geografia-fisica/1580"), "D1.0050": ("snorre", "3914")}


def load_termframe(db):
    """Load the karst terms chosen from TermFrame (en, sl, hr) and link each concept to one of ours, or start one.

    Among concepts with the same English name, one whose Slovenian or Croatian name agrees comes first.
    """
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        "termframe-karst", "TermFrame: Terms, definitions and semantic annotations for karstology, CLARIN.SI, 2021",
        "http://hdl.handle.net/11356/1463", "CC BY 4.0; credit the authors and state changes", "2026-12-31"))
    names, by_english, size = defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(int)
    for concept, language, text, normalized in db.execute(
            "SELECT ce.concept_id, t.language, t.text, t.normalized FROM term t"
            " JOIN concept_entry ce ON ce.entry_id = t.entry_id"
            " WHERE t.term_type = 'term' AND t.language IN ('en', 'sl', 'hr')"):
        size[concept] += 1
        if language == "en":
            by_english[normalized].add(concept)
        else:
            names[language][concept].add(text)
    entries = defaultdict(lambda: defaultdict(list))
    for row in read(TERMFRAME):
        entries[row["key"]][row["language"]].append(row["text"])
    attached = 0
    for key, terms in entries.items():
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           ("termframe-karst", key, "karstology")).lastrowid
        db.executemany("INSERT INTO term (entry_id, language, text, normalized) VALUES (?,?,?,?)",
                       [(entry, language, text, normalize(text)) for language in terms for text in terms[language]])
        choices = [(not any(names[language][concept] and alike(terms[language], names[language][concept])
                            for language in ("sl", "hr")), position, -size[concept], concept)
                   for position, text in enumerate(terms["en"]) for concept in by_english[normalize(text)]]
        if key in TERMFRAME_SAME:
            concept = db.execute("SELECT ce.concept_id FROM concept_entry ce JOIN entry e ON e.id = ce.entry_id"
                                 " WHERE e.source_id = ? AND e.source_key = ?", TERMFRAME_SAME[key]).fetchone()[0]
            attached += 1
        elif choices and key not in TERMFRAME_OTHER:
            concept = min(choices)[-1]
            attached += 1
        else:
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (terms["en"][0], int(bool(choices)))).lastrowid
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,'english-exact')",
                   (concept, entry))
    return attached, len(entries) - attached


GEOERA = ROOT / "published" / "geoera-keywords"
# Thesaurus ids, decided by reading (2026-12-30). SAME: the declared match is the same thing under another English
# name (opencast, open pit mining). BY_MATCH: the match fits better than the concept with the same name.
GEOERA_SAME = {10, 12, 14, 19, 34, 37, 40, 498, 801, 802, 1128, 1129, 1141, 1168, 1175, 1176, 1182, 1187, 1240, 1673,
               1704, 1892, 1921, 1958, 1966, 1967, 1968, 1970, 1971, 1978, 1999, 2370}
GEOERA_BY_MATCH = {4, 472, 506}
# Same English name, another thing: joint and layering in rock, mica (elsewhere isinglass), rainfall under "fall".
GEOERA_OTHER = {303, 307, 914, 2354, 2422, 2500, 2529}
# Left out: words too general to link (impact, supply), and labels that qualify or name an organisation or document.
GEOERA_SKIP = {580, 1117, 1165, 1472, 1478, 1483, 1520, 1597, 2345, 2346, 2349, 2449, 2495}
GEOERA_SKIP_NEW = set("""
    intermittent|seasonal|ephemeral|lithic|argillic|micaceous|pelitic|polymictic|monomictic|bioclastic|intraclastic|
    mono mineralic|volcanic lithic|quartz feldspar pelitic|sediment-hosted|secondary|epithermal|ultramafic|mafic|
    subaluminous|carbonaceous|calcsilicate bearing|petroliferous|carbonate bearing|metaluminous|feldspathic|dolomitic|
    asphaltic|metallic oxide bearing|sulfide bearing|phosphatic|ferruginous|ferromagnesian|peraluminous|peralkaline|
    silicic|calcsilicate|impure calcsilicate or carbonate|monomineralic carbonate|social|active|inactive|economic|
    injured|isolated|stabilised|dormant|evacuated|reactivated|fatalities|sustainable|transboundary|cross-border|geogenic|
    conformant|not conformant|anomalies|gases|european|national|global|IMS|WDC|INTERMAGNET|GSN|UEGN|WFD|TCA|TCE|
    PCE - perchloroethylene|HSRCL|structural geology elements|key geological features|earth resource material role|
    raw material role|treshold|overuse|scarcity|best practice|harmonization|governance|controlled activity|
    electronic European Minerals Yearbook|Pan-European net-precipitation map|common utility network elements|
    dwelling area setting|annotated R2R model|natural pathway|anthropogenic pathway|end use potential|mineral project|
    geological objects collection|catalogue of methods""".replace("\n    ", "").strip().split("|"))
GEOERA_SKIP_PATTERN = re.compile(r"\(category|[,/]|gemstone|chemistry$|detrital mode|hydrogeochemical type|[Cc]ode$|Guide$"
                                 r"|Alpine$|Variscan$|hydrogeological object|^[A-Z][a-z]+an$")
GEOERA_SERVICE_LISTS = {"SpatialDataServiceCategory", "SpatialDataServiceType"}


def load_geoera(db):
    """Load the GeoERA Keyword Thesaurus and link each concept to one concept of the glossary, or start one.

    A concept goes to the one with the same English name whose other names agree best; the matches the thesaurus
    declares only decide between equals, since many are loose (erosion hazard to erosion). What is left starts a
    concept if it has names in five languages and is not a value of an INSPIRE code list left out above, an era
    or a qualifier. The rest stays in the published file, with Ukrainian.
    """
    source = "geoera-keywords"
    db.execute("INSERT INTO source VALUES (?,?,?,?,?)", (
        source, "GeoERA Keyword Thesaurus, European Geological Data Infrastructure (EuroGeoSurveys)",
        "https://data.geoscience.earth/ncl/geoera/keyword", "CC BY 4.0; credit GeoERA and EuroGeoSurveys", "2026-12-30"))
    names, by_english, by_key = defaultdict(lambda: defaultdict(set)), defaultdict(set), {}
    for concept, origin, key, language, text, normalized in db.execute(
            "SELECT ce.concept_id, e.source_id, e.source_key, t.language, t.text, t.normalized FROM term t"
            " JOIN entry e ON e.id = t.entry_id JOIN concept_entry ce ON ce.entry_id = e.id"
            " WHERE t.term_type = 'term'"):
        by_key[origin, key] = concept
        if language == "en":
            by_english[normalized].add(concept)
        else:
            names[concept][language].add(text)
    labels = defaultdict(lambda: defaultdict(list))
    with lzma.open(GEOERA / "geoera_labels.csv.xz", "rt", encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            language = {"no": "nb"}.get(row["language"], row["language"])
            if language != "uk":
                labels[int(row["id"])][language].append((re.sub(r" \([A-Z]{2,5}\)$", "", row["label"]), row["status"]))
    attached = own = left = 0
    for row in read(GEOERA / "geoera_concepts.csv"):
        key, terms, matches, lists = int(row["id"]), labels[int(row["id"])], set(), set()
        for address in filter(None, row["matches"].split(" | ")):
            path = address.rstrip("/").split("/")
            if "eionet.europa.eu/gemet" in address:
                matches.add(by_key.get(("gemet", "/".join(path[-2:]))))
            elif "geosciml.org" in address:
                matches.add(by_key.get(("cgi-vocabularies", "/".join(path[-2:]))))
                if path[-2] == "ischart":
                    lists.add("ischart")
            elif "inspire.ec.europa.eu" in address:
                matches.add(by_key.get(("inspire-registry", "/".join(path[3:]))))
                if len(path) > 5:
                    lists |= {path[4]} - INSPIRE_VALUE_LISTS - GEOERA_SERVICE_LISTS
        matches.discard(None)

        def fit(concept):
            shared = [l for l in terms if l != "en" and names[concept].get(l)]
            agree = sum(alike({text for text, _ in terms[l]}, names[concept][l]) for l in shared)
            return agree / len(shared) if shared else 0, concept in matches, len(shared), -concept

        english = terms["en"][0][0]
        same = set() if key in GEOERA_OTHER else by_english[normalize(english)]
        if key in GEOERA_SAME | GEOERA_BY_MATCH:
            same = matches
        if key in GEOERA_SKIP or len(terms) < 2 or not same and (
                len(terms) < 5 or lists or "Geochronology" in row["categories"] or english in GEOERA_SKIP_NEW
                or GEOERA_SKIP_PATTERN.search(english)):
            left += 1
            continue
        if same:
            concept = max(same, key=fit)
            attached += 1
        else:
            concept = db.execute("INSERT INTO concept (label, ambiguous) VALUES (?,?)",
                                 (english, int(bool(by_english[normalize(english)])))).lastrowid
            own += 1
        entry = db.execute("INSERT INTO entry (source_id, source_key, subject) VALUES (?,?,?)",
                           (source, str(key), row["categories"] or None)).lastrowid
        db.execute("INSERT INTO concept_entry (concept_id, entry_id, method) VALUES (?,?,?)",
                   (concept, entry, "english-exact"))
        db.executemany("INSERT INTO term (entry_id, language, text, normalized, status) VALUES (?,?,?,?,?)",
                       [(entry, language, text, normalize(text), "preferred" if status == "preferred" else "admitted")
                        for language in sorted(terms) for text, status in terms[language]])
    return attached, own, left


CHECKED_SENSES = ("inspire-registry", "cgi-vocabularies", "eurovoc")


def mark_homonyms(db):
    """Mark ambiguous the concepts where a source shares the English term and nothing else.

    An entry of CHECKED_SENSES that can be compared with the other sources of its concept in two or
    more languages, and agrees in none, is probably another sense: canopy, of a roof or of a forest.
    GeoERA, the Estonian termbases and TermFrame are left out: their links were checked by hand when loading, and they often word
    the same thing a little differently.
    """
    concepts = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for concept, entry, source, language, text in db.execute(
            "SELECT ce.concept_id, e.id, e.source_id, t.language, t.normalized FROM concept_entry ce"
            " JOIN entry e ON e.id = ce.entry_id JOIN term t ON t.entry_id = e.id"
            " WHERE t.language != 'en' AND t.term_type != 'search'"
            " AND e.source_id NOT IN ('geoera-keywords', 'geoinformaatika-et', 'kaugseire-et',"
            " 'geomorfoloogia-et', 'planeerimine-et', 'limnoloogia-et', 'meteoroloogia-et', 'ats-lexicon',"
            " 'oceans-vocabulary', 'termframe-karst')"):
        concepts[concept][(source, entry)][language].add(text)
    marked = set()
    for concept, entries in concepts.items():
        for (source, entry), names in entries.items():
            if source not in CHECKED_SENSES:
                continue
            others = defaultdict(set)
            for (other, _), terms in entries.items():
                if other != source:
                    for language, texts in terms.items():
                        others[language] |= texts
            shared = [language for language in names if language in others]
            if len(shared) > 1 and not any(names[l] & others[l] for l in shared):
                marked.add(concept)
    db.executemany("UPDATE concept SET ambiguous = 1 WHERE id = ?", [(c,) for c in marked])
    return len(marked)


def main():
    DATABASE.parent.mkdir(exist_ok=True)
    DATABASE.unlink(missing_ok=True)
    db = sqlite3.connect(DATABASE)
    # The file is rebuilt from scratch each time: keep it in memory rather than guard against a crash.
    db.executescript("PRAGMA cache_size = -400000; PRAGMA journal_mode = MEMORY; PRAGMA synchronous = OFF;")
    db.executescript(SCHEMA.read_text(encoding="utf8"))

    # The MLGT extract is held back until ISO confirms the reuse terms (published/iso-mlgt/README.md).
    if MLGT.exists():
        rows = read(MLGT)
        load(db, "iso-tc-211-mlgt-geolexica", rows[0]["source"], rows[0]["source_address"],
             rows[0]["source_licence"], rows[0]["retrieved"], rows,
             "concept_id", "iso_reference", mlgt_status, None)
    else:
        print("MLGT extract not found; building without the ISO/TC 211 MLGT (see published/iso-mlgt/README.md)")
    rows = read(IATE)
    load(db, "iate", rows[0]["source"], rows[0]["source_address"],
         "Download file: not copyright protected, per IATE legal notice", rows[0]["retrieved"],
         rows, "concept_id", "subject_fields",
         lambda row: IATE_STATUS.get(row["evaluation"], "unknown"), "reliability_code")

    load_snorre(db)
    load_lisa(db)
    load_geonorge_codelists(db)
    load_corine_no(db)
    load_gemet(db)
    load_inspire_regulation(db)
    load_osm_schema(db)
    load_int1(db)
    load_en_is_glossary(db)
    load_inspire_registry(db)
    load_cgi(db)
    load_usgs_is(db)
    load_ngii(db)
    load_agrovoc(db)
    load_eurovoc(db)
    load_lx(db)
    load_asprs_ar(db)
    load_eu_acts(db)
    link_exact_english(db)
    load_termcat(db)
    print("termcat: attached, own concepts, of which homonyms", link_termcat(db))
    load_landslides_no(db)
    print("cauvin: attached, own concepts", load_cauvin(db))
    print("cfc: linked by French name, unlinked", load_cfc(db))
    print("geoinformatics-sl: attached, own concepts, unlinked", load_geoinformatics_sl(db))
    print("geoera-keywords: attached, own concepts, left in the file", load_geoera(db))
    print("termframe-karst: attached, own concepts", load_termframe(db))
    for source in EKILEX:
        print(source[0], "attached, own concepts, unlinked", load_ekilex(db, *source))
    loaded = load_arnastofnun(db)
    print("icelandic pivot: links, concepts, ambiguous", link_icelandic_pivot(db, loaded))
    print("same English, no other name in common", mark_homonyms(db))
    load_gui_labels(db)
    load_geonorge_resources(db)
    db.commit()

    print("entries", db.execute("SELECT COUNT(*) FROM entry").fetchone()[0])
    print("terms", db.execute("SELECT COUNT(*) FROM term").fetchone()[0])
    print("concepts", db.execute("SELECT COUNT(*) FROM concept").fetchone()[0])
    print("gui labels", db.execute("SELECT COUNT(*) FROM gui_label").fetchone()[0])
    print("ambiguous", db.execute("SELECT COUNT(*) FROM concept WHERE ambiguous = 1").fetchone()[0])
    print("multi-source", db.execute(
        "SELECT COUNT(*) FROM (SELECT ce.concept_id FROM concept_entry ce JOIN entry e ON e.id = ce.entry_id"
        " GROUP BY ce.concept_id HAVING COUNT(DISTINCT e.source_id) > 1)").fetchone()[0])
    for language, count in db.execute(
        "SELECT language, COUNT(DISTINCT concept_id) FROM candidate_term GROUP BY language ORDER BY 2 DESC"
    ):
        print(language, count)


if __name__ == "__main__":
    main()
