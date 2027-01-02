# Licensing of the glossary and its search lexicon

What has to be true before the glossary, or the search lexicon exported from it, ships in
another product: the QGIS semantic plugin search (MIT) plans to use it to enrich its static
model, and a Hugging Face dataset is planned.

Project policy (`dec-glossary-vs-corpus-licensing`) holds that term equivalents with their
sense are not a derived work of a source. That is enough for research builds; for a
distributed product, sources with no stated licence still need confirmation from their
holder.

## Sources in the search lexicon

State on 2026-11-12, except where a row gives a later date. Rows are lexicon rows (terms per concept and language, abbreviations
excluded).

| Source | Rows | Licence | Status for shipping | Obligation |
|---|---:|---|---|---|
| SNORRE, Språkbanken sbr-24 | 167,911 | CC BY 4.0 | cleared | credit Standard Norge |
| LÍSA glossary | 16,178 | open to everyone, per LÍSA (December 2026); no formal licence named | cleared: treated as compatible with CC BY-SA 4.0 | credit "LÍSA, organisation for geographical information in Iceland" |
| ISLEX 2026-02 | 7,714 | CC BY-SA 4.0 | cleared | credit; share-alike |
| ISO/TC 211 MLGT | 4,041 (local only) | © ISO/TC 211, none stated | permission asked of ISO/TC 211; **data held** pending their answer | — |
| IATE download, GIS and sister fields, 24 EU languages (2026-12-16; GIS alone, 14 languages: 3,749) | 52,043 | not copyright protected | cleared | credit "Download IATE, European Union, 2026" |
| Icelandic-Polish dictionary | 3,236 | CC BY-SA 4.0 | cleared | credit; share-alike |
| Icelandic-French dictionary | 2,629 | CC BY-SA 4.0 | cleared | credit; share-alike |
| Geonorge metadata code lists | 525 | none stated | **to confirm** with Kartverket (likely NLOD) | — |
| English-Icelandic glossary 21.09 | not yet exported | CC BY 4.0 | cleared | credit the authors and the institute |
| INSPIRE regulation names (2026-12-26) | 12,186 | EU legal text; EEA translations | cleared | acknowledge the source (EUR-Lex, EEA Supplement) |
| OpenStreetMap tagging schema (2026-12-16) | 32,335 | ISC | cleared | keep the ISC notice |
| GEMET (EEA) (2026-12-16) | 168,763 | CC BY 4.0 | cleared | credit the EEA |
| INSPIRE registry (2026-12-16) | 28,007 | CC BY 4.0 | cleared | credit the European Commission, state changes |
| EuroVoc (2026-12-16) | 27,096 | reuse decision 2011/833/EU, per data.europa.eu | cleared | credit "© European Union, EuroVoc" |
| CGI geoscience vocabularies (2026-12-16) | 4,298 | CC BY 4.0 | cleared | credit CGI-IUGS, state changes |
| USGS Open-File Report 95-807 (2026-12-16) | 1,080 | US government work, public domain in the United States | cleared; no licence is stated for other countries | credit the USGS |
| NGII Spatial Information Glossary (2026-12-17) | 3,621 | KOGL Type 1, as marked on K-term | cleared | credit NGII and the National Institute of Korean Language |
| LX cadastral glossary (2026-12-17) | 1,099 | no restriction on use, per data.go.kr | cleared | credit LX |
| ASPRS glossary, Arabic translation (2026-12-24) | 381 | none stated | included by project decision: term pairs only, not treated as a derived work | credit M. A. Tarabzouni and ASPRS |
| EU acts on geodata and space, Maltese and Irish (2026-12-26) | 190 | EU legal texts, Decision 2011/833/EU; consolidated texts CC BY 4.0 | cleared | credit "© European Union, https://eur-lex.europa.eu", state changes |
| TERMCAT physical geography and meteorology (2026-12-26) | 11,501 | CC BY 3.0, HTML edition only (XML is CC BY-ND) | cleared | credit TERMCAT and both titles, state changes |
| Norwegian landslide terms (2026-12-28) | 28 | CC BY 4.0 | cleared | credit Bondevik & Rüther 2025, Norwegian Journal of Geology, state changes |
| French-English cartography glossary, C. Cauvin-Reymond (2026-12-30) | 903 | CC BY 4.0 | cleared | credit the author, Cybergeo and doi:10.7910/DVN/KGZTIT, state changes |
| Glossaire de cartographie, CFC, as given to Wiktionary (2026-12-30) | 90 | CC BY-SA 4.0 | cleared | credit the CFC and the Wiktionary contributors; share alike |
| Slovenian geoinformatics dictionary, V2-2133 (2026-12-30) | 653 | CC BY 4.0 | cleared; the later entries in the ZRC yearly volumes are CC BY-NC-ND and not used | credit the authors and Geodetska uprava RS, state changes |
| GeoERA Keyword Thesaurus (2026-12-30) | 25,103 | CC BY 4.0 | cleared | credit GeoERA and EuroGeoSurveys, state changes |
| Estonian geoinformatics termbase, Sõnaveeb (2027-01-01) | 1,205 | CC BY 4.0 | cleared; definitions quoted from other authors not published | credit Eesti Keele Instituut, Sõnaveeb and the termbase, state changes |
| Estonian remote sensing termbase, Sõnaveeb (2027-01-01) | 110 | CC BY 4.0 | cleared; definitions quoted from other works not published | credit Eesti Keele Instituut, Sõnaveeb and the termbase, state changes |
| Estonian geomorphology termbase, Sõnaveeb (2027-01-01) | 476 | CC BY 4.0 | cleared; the compiler worded the definitions from various sources he does not name | credit Tiit Hang, Eesti Keele Instituut, Sõnaveeb and the termbase, state changes |
| Estonian spatial planning termbase, Sõnaveeb (2027-01-01) | 444 | CC BY 4.0 | cleared; definitions quoted from laws and other authors are left out | credit Eesti Keele Instituut, Sõnaveeb and the termbase, state changes |
| Estonian dictionary of limnology, Sõnaveeb (2027-01-02) | 14,475 | CC BY 4.0 | cleared; definitions quoted from other works are left out | credit Toomas Kõiv, Eesti Keele Instituut, Sõnaveeb and the dictionary, state changes |
| ATS Lexicon, Antarctic Treaty Secretariat (2027-01-02) | 2,146 | CC BY 4.0 | cleared; stated for all Secretariat publications, not on the lexicon itself | credit the Secretariat of the Antarctic Treaty, state changes |
| Vocabulaire des océans, DGLFLF and Realiter (2027-01-02) | 2,892 | Licence Ouverte 2.0 | cleared; stated for the whole FranceTerme site, the file says only "© DGLFLF" | credit the DGLFLF and Realiter, with the date |
| Estonian termbase of meteorology and climatology, Sõnaveeb (2027-01-02) | 12,197 | CC BY 4.0 | cleared; definitions quoted from other works are left out | credit the committee of the Estonian Meteorological Society, Eesti Keele Instituut, Sõnaveeb and the termbase, state changes |
| TermFrame, karst terms (2027-01-01) | 445 | CC BY 4.0 | cleared; definitions are quotations and not published | credit Vintar et al. 2021, hdl:11356/1463, state changes |
| AGROVOC (FAO) (2026-12-16) | 85,390 | CC BY 3.0 IGO | cleared | credit the FAO |
| CORINE Land Cover nomenclature (NIBIO) | not yet exported | NLOD 1.0 | cleared | credit NIBIO |

`tools/opencc/` holds two character tables from OpenCC (Apache License 2.0; licence text beside them), used by
the tools only. No lexicon term comes from them.

Not in the lexicon: QGIS GUI labels (GPL-2.0), Geonorge application strings (MIT), ensk.is
(PDDL, registered, not loaded).

## Consequences

- **Share-alike.** The Árni Magnússon dictionaries are CC BY-SA 4.0, so a lexicon or dataset
  that includes their terms is released under CC BY-SA 4.0. This answers
  `cand-glossary-licence` for any release that includes them. A CC BY-SA data file can ship
  next to MIT plugin code as a separate work; the plugin code keeps its licence.
- **Credits.** A release carries one attribution file naming Standard Norge, the EU (IATE),
  the Árni Magnússon Institute (with the dictionary handles), LÍSA and any source confirmed later.
- **Unconfirmed sources.** A release can be built without MLGT and the Geonorge code
  lists. Each `source_id` is kept per row, so filtering is a one-line change. In the
  acceptance test most of the gain on Norwegian themes came from the keyword part and the
  Geonorge code lists, so confirming Kartverket matters most for search.
- **SNORRE release.** Språkbanken also publishes a 2018 XML export (sbr-48) under CC0 with
  Bokmål, Nynorsk and English only. Switching to it would remove the credit obligation for
  those languages but lose French and German.

## Nautical chart symbols (INT 1)

INT 1 editions key every chart symbol by the IHO S-4 reference, so they would join across
languages by code. Their licences are the obstacle (as reported by the project owner,
2026-11-13, texts still to be read):

| Edition | Languages | Terms as reported |
|---|---|---|
| Kartverket INT 1 (2020) | nb, en | all rights reserved for chart reproduction; nothing on text reuse |
| UKHO English edition, also distributed by IHO | en | UKHO: internal use only; IHO: its own restrictive licence (IHO redistributing a UKHO internal-use text is itself questionable) |
| Canadian Hydrographic Service, Chart 1 | en, fr | free download; private use allowed, commercial use forbidden; collective non-commercial use not addressed |

**IHO policy** on the use of its materials (iho.int, last modified 2025-10-02) allows reuse of
public IHO material for non-commercial, educational or research purposes *without modification*,
with attribution, date and version, keeping original notices. Adapting, translating or creating
derivative content needs prior approval from the IHO Secretariat (info@iho.int, subject
"Branding/Materials Use Request", stating intended use and audience, a sample, duration and
scope); commercial use needs a formal agreement. Extracting term equivalents and linking them
across languages is modified use, so IHO material (S-32 Hydrographic Dictionary, the English
INT 1, S-4, S-23) needs approval before it enters a released glossary.

The Norwegian extract is kept locally (`published/int1/README.md`). A request to
Kartverket can cover INT 1 and the Geonorge code lists together; an IP licence for CHS
Chart 1 / Carte 1 (October 2026 edition,
<https://waves-vagues.dfo-mpo.gc.ca/library-bibliotheque/chs-shc-chart1-carte1-202610-4134361x.pdf>)
was requested from CHS on 2026-11-13.

## Hugging Face dataset

The card must state the licence in YAML front matter at the top of `README.md`, and
document fields, counts, version and each source's licence and credit. The ensk.is dataset
on Hugging Face shows what happens otherwise: its licence block sits after the text, so the
site shows no licence.
