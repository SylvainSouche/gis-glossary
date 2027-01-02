# gis-glossary

A multilingual glossary of GIS, geography and earth-science terms, built from audited
sources, with the origin and licence of every term recorded.

**What it is for:** search and translation inside a GIS, mainly QGIS.

- **Search across languages.** A user types an English query and finds layers, datasets and
  metadata written in Icelandic, Norwegian, Polish or French, and the reverse. The QGIS
  plugins this targets run a small static embedding model with no server; the glossary
  supplies the technical vocabulary those models lack, as keywords and as concept vectors.
- **Assisted translation.** Layer descriptions and documentation translated by a model,
  with the glossary supplying consistent, correct technical terms and exact QGIS interface
  labels.

## Languages

| Tier | Languages |
|---|---|
| 1 | English, French, Spanish, German, Italian |
| 2 | Norwegian (Bokmål and Nynorsk, held separately), Icelandic, Danish, Polish, Slovenian |
| 3 | Greek, Romanian, Bulgarian, Slovak, Swedish |
| 4 | Finnish, Czech, Croatian, Dutch, Estonian, Hungarian, Irish, Latvian, Lithuanian, Maltese, Portuguese |
| 5 | Russian, Japanese, Chinese (Simplified, Traditional, Hong Kong), Korean, Arabic, Turkish, Catalan |

These are the 34 languages of [langid-32](https://huggingface.co/datasets/SylvainSouche/langid-32).
Tiers 4 and 5 are loaded but **not tested**: the search test covers tiers 1 to 3 only.

## Where it stands

- **Sources:** 86 sources audited ([registry](registry/sources.csv)); 36 loaded into the
  public glossary build, which links them into about 57,900 concepts by
  English term, by Icelandic term for the Icelandic dictionaries, and by code where a source
  has one ([data model](docs/data-model.md)).
- **Search test:** an [acceptance test](tests/acceptance/README.md) asks whether an English
  query finds records in another language well enough to be usable. On real Norwegian
  catalogue records (Geonorge) the answer is yes; on the EU languages, measured on INSPIRE
  concepts, not yet ([results](docs/evaluations/embedding-tests.md)).
- **Next:** review of automatic concept links, a glossary built from real layer metadata and
  field names, and a Hugging Face dataset.

## Sources and licences

The glossary keeps term equivalents with their sense, never definitions or running text
from a source unless its licence allows it. Each folder in [`published/`](published/README.md)
has an `ATTRIBUTION.md`.

| Source | Languages | Licence |
|---|---|---|
| SNORRE word list, Standard Norge (Språkbanken) | nb, nn, en, fr, de | CC BY 4.0 |
| INSPIRE Regulation (EU) 1089/2010, official names | 14 EU languages, nb, is | EU legal text, reuse with acknowledgement |
| INSPIRE registry, European Commission | 23 EU languages, all but Irish | CC BY 4.0 |
| EuroVoc, Publications Office of the EU (terms shared with another source) | 24 EU languages | reuse allowed, with acknowledgement |
| CGI geoscience vocabularies, IUGS | en, de, es, fi, it, fr, sv, zh-Hans, ja, ko; a few nl | CC BY 4.0 |
| Icelandic-English geoscience glossary, US Geological Survey | is, en | public domain in the United States |
| Spatial Information Glossary, National Geographic Information Institute (Korea), through K-term | ko, en | KOGL Type 1 |
| Cadastral glossary, Korea Land and Geospatial Informatix Corporation (terms shared with another source) | ko, en | no restriction on use |
| OpenStreetMap tagging schema (iD presets and fields) | all but Maltese | ISC |
| GEMET, European Environment Agency | all but Nynorsk, Japanese and Korean | CC BY 4.0 |
| AGROVOC, FAO (terms shared with another source) | all but Icelandic; thin in the Baltic languages, Maltese, Irish and Croatian | CC BY 3.0 IGO |
| Glossary of the Mapping Sciences, Arabic translation by M. A. Tarabzouni (ASPRS) | ar, en | none stated; term pairs only |
| Terms defined in EU acts on geodata and space | mt, ga, en | EU legal text, reuse with acknowledgement |
| Terminologia Oberta: physical geography, meteorology, TERMCAT | ca, es, en, fr, it, de | CC BY 3.0 |
| New terms for landslides and avalanches, Bondevik & Rüther | nn, nb, en | CC BY 4.0 |
| Bilingual glossary for cartography, Cybergeo | en, fr | CC BY 4.0 |
| Glossaire de cartographie, Comité français de cartographie | fr | CC BY-SA 4.0 |
| Multilingual dictionary of geoinformatics, UL FGG and ZRC SAZU | sl, en, de | CC BY 4.0 |
| GeoERA Keyword Thesaurus, EuroGeoSurveys | 22 languages | CC BY 4.0 |
| TermFrame karst terms, CLARIN.SI | en, sl, hr | CC BY 4.0 |
| Sõnaveeb termbases: geoinformatics, remote sensing, geomorphology, spatial planning, limnology, meteorology, Institute of the Estonian Language | et, en; some de, fr, es, ru | CC BY 4.0 |
| ATS Lexicon, Secretariat of the Antarctic Treaty | en, es, fr, ru | CC BY 4.0 |
| Vocabulaire des océans, DGLFLF and Realiter | fr, en, it, ca, es, pt, ro | Licence Ouverte 2.0 |
| IATE, European Union (GIS and sister fields) | EU languages | reuse allowed, with acknowledgement |
| CORINE Land Cover nomenclature, NIBIO | nb, en | NLOD 1.0 (dataset legend) |
| **ISO/TC 211 Multi-Lingual Glossary of Terms** | en and 6 others | **permission asked of ISO/TC 211; data held pending their answer, see [published/iso-mlgt/](published/iso-mlgt/README.md)** |
| ISLEX, Icelandic-French and Icelandic-Polish dictionaries, Árni Magnússon Institute | is, da, nb, nn, sv, fo, fi, fr, pl | CC BY-SA 4.0 |
| English-Icelandic glossary 21.09, Árni Magnússon Institute | en, is | CC BY 4.0 |
| Geonorge metadata code lists and application strings, Kartverket | nb, en | code lists: to confirm; strings: MIT |
| QGIS interface labels | 12 languages | GPL-2.0 |
| LÍSA word list (Orðalisti LÍSU) | is, en | open to everyone, per LÍSA; see [published/lisa/](published/lisa/README.md) |

What shipping the glossary in another product requires is set out in
[docs/licensing.md](docs/licensing.md).

## Repository layout

| Folder | Content |
|---|---|
| [`registry/`](registry/README.md) | What we know about each source: audit, licence, coverage |
| [`sources/`](sources/README.md) | Source files we may redistribute; restricted ones are fetched, not stored |
| [`published/`](published/README.md) | Term lists generated from the sources, with attribution |
| `schema/` | SQLite schema of the glossary |
| [`tools/`](tools/README.md) | Scripts that fetch, extract, build and export |
| [`tests/acceptance/`](tests/acceptance/README.md) | The search acceptance test |
| [`docs/`](docs/README.md) | Data model, licensing, audits and evaluations |
| `project-model/` | Requirements, observations and decisions, written by a script |

## Running it

```bash
pip install -r requirements.txt
python3 tools/check_registry.py      # validate the registry and attributions
python3 tools/build_glossary.py      # build build/glossary.sqlite (about 5 minutes)
python3 tools/export_lexicon.py      # export the search lexicon
```

The search acceptance test and the translation trial run on GitHub Actions
(**Search acceptance test** and **Translate**, from the Actions tab).

## Licence

The code is under the [MIT licence](LICENSE). Data keeps the licence of its source, stated
in each folder's `ATTRIBUTION.md`; a release that includes the Árni Magnússon Institute
dictionaries is CC BY-SA 4.0.

## Contact

Maintained by [SylvainSouche](https://github.com/SylvainSouche). Corrections, missing terms
and source suggestions are welcome as issues.
