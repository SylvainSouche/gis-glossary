# Tools

Run from any directory.

| Script | Purpose |
|---|---|
| `check_registry.py` | Validates the registry and that published and open folders have attribution |
| `fetch_restricted.sh [--force]` | Collects restricted documents from their original sources |
| `publish_mlgt.sh` | Fetches the sources, then regenerates `published/iso-mlgt/mlgt_terms.csv` (kept out of git) |
| `extract_mlgt.py` | Extracts MLGT terms to CSV; called by `publish_mlgt.sh` |
| `score_translation.py` | Counts terminology traps in machine translations against a reference |
| `build_glossary.py` | Builds `build/glossary.sqlite` from the published term lists |
| `export_lexicon.py [OUTPUT] [--holdout CORPUS] [--exclude SOURCE]` | Exports the search lexicon; `--holdout` leaves out the regulation and registry names of the INSPIRE feature types the acceptance test uses; `--exclude` leaves out a whole source |
| `build_parallel_corpus.py` | Builds aligned paragraphs from three EU environmental directives (Cellar API, about 60 MB; run on Actions) |
| `extract_qgis_gui.py [COMMIT]` | Publishes QGIS interface labels from a pinned commit |
| `assisted_translate.py` | Translates a text with Ollama, routed or with labels and terms |
| `extract_lisa.py` | Extracts LÍSA Icelandic-English term pairs |
| `extract_iate.py` | Selects terms for GIS and its sister fields from the stored IATE export |
| `extract_qgis_headings.py` | Aligns QGIS manual headings across languages |
| `extract_geonorge.py codelists\|resources` | Publishes Geonorge metadata code lists (nb/en) or Geonorge application strings from pinned commits |
| `extract_gemet.py PATH` | Publishes GEMET labels for the target languages from `gemet.rdf.gz` (7.4 MB, CC BY 4.0) |
| `extract_agrovoc.py PATH` | Publishes AGROVOC labels for the target languages from `agrovoc_core.nt.zip` (75 MB, CC BY 3.0 IGO) |
| `extract_inspire_registry.py FOLDER` | Publishes INSPIRE registry names from the registry's JSON files, one per language |
| `extract_cgi.py PATH` | Publishes CGI geoscience vocabulary labels from a GitHub archive of cgi-vocabs at a pinned commit (0.4 MB) |
| `extract_eurovoc.py FOLDER` | Publishes EuroVoc preferred terms in the fields near GIS from the Excel exports (13 MB) |
| `fetch_kterm_list.py GLOSSARY OUTPUT` | Lists the KOGL Type 1 terms of one glossary on K-term (12 MB for 1,900 terms) |
| `extract_ngii.py LIST TERMS` | Publishes NGII Korean-English pairs for the terms in that list |
| `extract_lx.py FILE` | Publishes the LX cadastral pairs from the data.go.kr CSV (0.4 MB) |
| `extract_asprs_ar.py VERDICTS OUTPUT` | Publishes the ASPRS Arabic terms that vetting supports; the verdict file is private |
| `extract_eu_acts.py FILE` | Publishes the Maltese and Irish terms of EU acts, and the Maltese INSPIRE names |
| `extract_termcat.py FILE` | Publishes TERMCAT physical geography and meteorology from the CC BY 3.0 HTML edition |
| `extract_landslides_no.py FILE` | Publishes the Norwegian landslide terms of Bondevik & Rüther (2025) |
| `extract_cauvin.py FILE` | Publishes Colette Cauvin-Reymond's French-English cartography glossary, with corrections |
| `extract_cfc.py [fetch] FILE` | Reads the pages Wiktionary received from the Comité français de cartographie and publishes the definitions |
| `extract_geoinformatics_sl.py REPORT.pdf` | Reads the Slovenian-English-German geoinformatics dictionary in the V2-2133 final report, with corrections |
| `extract_geoera.py KEYWORD.ttl` | Publishes the labels and declared matches of the GeoERA Keyword Thesaurus |
| `fetch_ekilex.py DATASET` | Downloads a termbase of Ekilex (Sõnaveeb) into `cache/ekilex/`; needs a free API key |
| `extract_termframe.py FILE` | Publishes the karst terms chosen by hand from TermFrame, in English, Slovenian and Croatian |
| `extract_ekilex.py` | Publishes the Estonian geoinformatics, remote sensing, geomorphology, spatial planning, limnology and meteorology termbases downloaded by `fetch_ekilex.py`, with corrections |
| `fetch_ats.py` | Downloads the ATS Lexicon of the Antarctic Treaty Secretariat into `cache/ats/` |
| `extract_ats.py` | Publishes the polar, earth science and sea terms chosen from the ATS Lexicon, without the names found wrong |
| `extract_oceans.py` | Publishes the Vocabulaire des océans, without the names found wrong and the definitions of other authors |
| `chinese.py` | Tells Simplified from Traditional Chinese and compares across the two, with the OpenCC tables in `opencc/`; tested by `tests/unit/test_chinese.py` |
| `extract_inspire_reg.py pdf\|cellar` | Official INSPIRE names keyed by technical name: Bokmål and Icelandic from EEA Supplement PDFs, EU languages from the Cellar API (run on Actions) |
| `extract_osm_schema.py [COMMIT]` | Publishes OpenStreetMap tagging-schema names keyed by tag from a pinned commit of id-tagging-schema (about 3 MB compressed) |
| `extract_int1.py [EDITION ...]` | Extracts symbol rows (codes and words only) of national INT 1 editions, no, da, es, from restricted copies; output kept out of git; needs pdfplumber |
| `extract_arnastofnun.py` | Downloads and flattens the Árni Magnússon dictionaries from CLARIN-IS; run on GitHub Actions (about 43 MB download) |

`extract_mlgt.py` needs PyYAML (see `requirements.txt`). The project model is
written with the discovery-driven-dev `model.py`.
