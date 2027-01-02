# Glossary data model

The schema is [`schema/glossary.sql`](../schema/glossary.sql). The database is
built by `tools/build_glossary.py` into `build/glossary.sqlite`, which is not
versioned.

**Purpose:** two uses. Assisted translation of layer descriptions and documents, where the
target is consistent, correct technical terms, not publication-quality prose; and
multilingual search, where an English query must find metadata written in other languages
(a lexicon exported from `candidate_term`, tested in
[evaluations/embedding-tests.md](evaluations/embedding-tests.md)).

## Principles

1. **Keep what each source says apart from what the project decides.** Sources are
   rebuilt from `published/`; decisions must survive a rebuild.
2. **A concept is one sense.** Sharing an English word does not make two entries the
   same concept.
3. **Automatic links are candidates.** Only review confirms them.
4. **GUI labels are not terminology.** They are copied exactly, per application
   version, and never chosen.
5. **No definitions from restricted sources.** `sense_note` is written by this project. Definitions from
   openly licensed sources go in `note`, with their address, and are not part of the lexicon.

## Tables

| Table | Holds | Filled by |
|---|---|---|
| `source` | Each loaded source, its address and licence | Loader |
| `entry` | One concept as one source records it | Loader |
| `term` | A term in a language, with type, status and reliability | Loader |
| `concept` | The project's unit of meaning | Automatic candidates, then review |
| `concept_entry` | Which entries express a concept, by what method | Automatic candidates, then review |
| `preferred_term` | The chosen term per concept and language | Review |
| `gui_label` | Exact software labels per version and context, indexed in both directions | Loader |

`candidate_term` is a view listing usable terms for each concept.

## Sources loaded

Counts from the build of 2026-11-12.

| Source | Licence | Entries | Concepts reached | Linked by |
|---|---|---:|---:|---|
| ISO/TC 211 MLGT, **local builds only** (held back) | none stated | 1,633 | 1,248 | English |
| IATE (GIS and sister fields)¹ | not copyright protected; credit | 3,595 | 3,417 | English |
| SNORRE (Standard Norge) | CC BY 4.0; credit Standard Norge | 50,616 | 39,292 | English |
| LÍSA glossary | open to everyone, per LÍSA; credit; term pairs only | 7,365 | 7,004 | English |
| Geonorge metadata code lists | none stated; names and codes only | 272 | 259 | English |
| INSPIRE regulation 1089/2010, official names | EU legal text; EEA translations | 737 | 717 | English; keyed by technical name |
| OpenStreetMap tagging schema | ISC | 5,090 | 1,090 | English; keyed by OSM tag; non-geographic tags attach-only |
| INT 1 national editions (Kartverket, Geodatastyrelsen, IHM), **local builds only** | all rights reserved; not redistributed | 846 | 608 | English; keyed by INT 1 code; long descriptions stored as phrases |
| GEMET (EEA) | CC BY 4.0 | 5,609 | 5,570 | English; Icelandic pivot |
| AGROVOC (FAO)² | CC BY 3.0 IGO | 8,027 | 3,866 | English, attach-only |
| INSPIRE registry³ | CC BY 4.0 | 1,788 | 1,784 | English; keyed by registry id |
| CGI geoscience vocabularies³ | CC BY 4.0 | 485 | 484 | English; preferred labels only |
| USGS Icelandic-English glossary³ | public domain in the United States | 499 | 496 | English |
| EuroVoc³ | reuse with acknowledgement | 1,617 | 1,127 | English, attach-only |
| NGII Spatial Information Glossary (Korea)⁴ | KOGL Type 1 | 1,781 | 1,774 | English |
| LX cadastral glossary (Korea)⁴ | no restriction | 596 | 520 | English, attach-only |
| ASPRS glossary, Arabic translation⁵ | none stated; credit; vetted term pairs only | 187 | 186 | English, attach-only |
| EU acts on geodata and space, Maltese and Irish⁶ | EU legal texts; reuse with acknowledgement | 175 | 88 | English, attach-only |
| TERMCAT physical geography and meteorology⁶ | CC BY 3.0 (HTML edition) | 2,357 | 2,357 | English, one concept per entry |
| Norwegian landslide terms, Bondevik & Rüther 2025⁷ | CC BY 4.0 | 9 | 9 | by hand |
| French-English cartography glossary, C. Cauvin-Reymond⁸ | CC BY 4.0 | 432 | 432 | English, checked by the French name |
| Glossaire de cartographie, Comité français de cartographie⁹ | CC BY-SA 4.0 | 848 | 90 | French name, read one by one |
| Slovenian geoinformatics dictionary, V2-2133¹⁰ | CC BY 4.0 | 210 | 209 | English, Slovenian and German names, read one by one |
| GeoERA Keyword Thesaurus¹¹ | CC BY 4.0 | 1,934 | 1,934 | English name, then agreement in other languages |
| Estonian geoinformatics termbase, Sõnaveeb¹² | CC BY 4.0 | 500 | 499 | English name, read one by one |
| Estonian remote sensing termbase, Sõnaveeb¹² | CC BY 4.0 | 46 | 45 | English name, read one by one |
| ATS Lexicon, Antarctic Treaty Secretariat¹⁵ | CC BY 4.0 | 565 | 565 | English name, read one by one |
| Vocabulaire des océans, DGLFLF and Realiter¹⁶ | Licence Ouverte 2.0 | 162 of 225 | 162 | English name, read one by one |
| Estonian termbase of meteorology and climatology, Sõnaveeb¹⁷ | CC BY 4.0 | 3,185 of 4,937 | 3,185 | English name, single words and doubtful links read |
| Estonian geomorphology termbase, Sõnaveeb¹² | CC BY 4.0 | 136 | 136 | English name, read one by one |
| Estonian spatial planning termbase, Sõnaveeb¹² | CC BY 4.0 | 238 | 208 | English name, read one by one |
| Estonian dictionary of limnology, Sõnaveeb¹⁴ | CC BY 4.0 | 2,569 | 1,627 | English name, confirmed by two other languages or read |
| TermFrame, karst terms¹³ | CC BY 4.0 | 138 | 138 | English name, read one by one |
| CORINE Land Cover nomenclature (NIBIO) | NLOD 1.0 (dataset legend) | 64 | 63 | English; keyed by CLC code |
| ISLEX (is → da nb nn sv fo fi) | CC BY-SA 4.0 | 80,489 | 910 | Icelandic |
| Icelandic-French dictionary | CC BY-SA 4.0 | 51,094 | 916 | Icelandic |
| Icelandic-Polish dictionary | CC BY-SA 4.0 | 57,876 | 1,036 | Icelandic |
| English-Icelandic glossary 21.09 | CC BY 4.0 | 113,566 | 11,205 | English, attach-only |

¹ Build of 2026-12-07, after the selection was widened to the sister fields of GIS
(`dec-iate-sister-fields`); the GIS selection alone gave 533 entries and 488 concepts.
895 of the 3,417 concepts are shared with another source. Finnish was added to the IATE
languages the same day.

² Only concepts whose English preferred label is already a term of another source; AGROVOC writes
countable nouns in the plural, so the singular is tried too and kept as the matching form.

³ Added 2026-12-16 (`dec-add-open-correspondences`). A source may file one concept in several
lists; those become one entry when their names agree. INSPIRE code list values are loaded for the
36 lists whose values name things, not for qualifiers such as *final* or *estimated*.

⁴ Added 2026-12-17 (`dec-add-korean-glossaries`). One entry per English term, so that synonyms of one
Korean term merge no concepts. LX joins concepts only: its file runs some English terms together.
Both have Korean and English only, so a homonym cannot be detected (*cell*: 셀 of a raster,
세포 of an organism).

⁵ Added 2026-12-24 (`dec-add-asprs-arabic`). Only pairs whose Arabic was found in Arabic technical texts in
the right context and meaning are loaded, as unreviewed candidates; no specialist has checked them. Terms
whose English name mainly has another sense here (*meter*, *track*) are left out.

⁶ Added 2026-12-26 (`dec-add-eu-acts-termcat`), handed over by the scrapping-gis project. EU terms whose legal
definition does not fit the concept of the same English name are left out (*legend*, *end point*). TERMCAT gives several
English synonyms per entry (*source*, *spring*), which would join concepts that other sources keep apart. So each
entry goes to one existing concept, the one whose French, Spanish and Catalan names agree best (833 entries), or
starts its own (1,524, of which 156 share an English term with another concept and are marked ambiguous). Links that
no other language confirms were read one by one on 2026-12-28; 31 entries of another sense (*key*, an island or a
map legend) are kept apart by `TERMCAT_OTHER_SENSE`.

⁷ Added 2026-12-28 (`dec-add-norwegian-landslide-terms`). Terms the authors propose have status `proposed`; older words
they call ambiguous (*flaumskred*: debris flow or debris flood) are search terms, never exported as translations.

⁸ Added 2026-12-30 (`dec-add-cauvin-cfc-glossaries`). 172 lines joined a concept, 260 started their own. A line joins when
the French names agree or the concept had none; the exceptions read by hand are in `CAUVIN_SAME` and `CAUVIN_OTHER`.
The author's advice (*jamais foundation*) is in the table `note`, kind `usage`.

⁹ Added 2026-12-30. French only, so an entry joins a concept when a single concept has its French name and the sense is
the same; 26 others were read and refused (`CFC_OTHER_SENSE`). The rest have no concept and are not exported. The
definitions are in the table `note`, kind `definition`, each with the address of its page.

¹⁰ Added 2026-12-30 (`dec-add-geoinformatics-sl`). One entry per sense, with the definition in `note`. 135 senses joined a
concept and 74 started 71 concepts of their own; one has no foreign name and is not linked. All 134 candidate links by
English name were read: 9 name another thing (*nivelir*, a surveying level, not a storey) and are in
`GEOINFORMATICS_SL_OTHER`. 11 senses join a concept under another English name (`GEOINFORMATICS_SL_SAME`).

¹¹ Added 2026-12-30 (`dec-add-geoera-keywords`). 1,601 of the 2,598 concepts joined one of ours and 333 started their own;
664 stay in the published file only: eras, commodity and status codes, other qualifiers, and concepts with too few
languages. The matches the thesaurus declares were read and not trusted alone (*yttrium* is matched to ytterbium): 32
are accepted under another English name (`GEOERA_SAME`). 634 concepts
point to GEMET, and 88 % of the labels that can be compared there are GEMET's own.

¹² Added 2027-01-01 (`dec-add-geoinformaatika-et`, `dec-add-kaugseire-et`, `dec-add-geomorfoloogia-et`,
`dec-add-planeerimine-et`). In geoinformatics, 302 concepts joined one of ours and 197 started their own; one has no
English name and is not linked. In remote sensing, 32 joined, 13 started their own, and one has only an abbreviation
(DIAS). In geomorphology, 62 joined and 74 started their own. In spatial planning, 53 joined, 155 started their own, one
has no English name, and 29 are not loaded (`EKILEX_SKIP`): social mobility, crime and poverty, which are not about
space, and translations that do not fit. All 452 candidate links were read: 42 name another thing (*spline*, a cable
clamp; *key*, a map legend) and are in `EKILEX_OTHER`. 51 join a concept under another English name or a better one of
several (`EKILEX_SAME`). Definitions quoted from other authors are not published.

¹³ Added 2027-01-01 (`dec-add-termframe-karst`). TermFrame takes its terms from publications, and some concepts mix several
things (*cone*, *hum*, *tower*), so only 138 of 1,086 are loaded, chosen by hand in `tools/extract_termframe.py`. 30 joined
one of our concepts, most of them TERMCAT's, and 108 started their own.

¹⁴ Added 2027-01-02 (`dec-add-limnoloogia-et`), in six languages. 1,112 concepts joined one of ours and 515 started
their own. 871 candidate links were confirmed by the names in two or more other languages and sampled; the 277 others
were read. The concepts that start their own were chosen by reading the unmatched names (`chosen.csv`): water, ice,
¹⁵ Added 2027-01-02 (`dec-add-ats-lexicon`). 565 of 3,180 terms were chosen by reading the names. 258 joined one of our
concepts and 307 started their own. Links that two other languages did not confirm were read: *dyke*, *sill*, *hummock*
and *ice stream* named another thing and start their own (`EKILEX_OTHER`), and 24 join a concept under another name
(`EKILEX_SAME`). 180 names were dropped as wrong, most of them Russian: a wave *crest* translated as a cross. The
Russian names are the weakest of the four and deserve a specialist's review.

¹⁶ Added 2027-01-02 (`dec-add-oceans-vocabulary`). 103 of the 225 concepts joined one of ours and 59 started their own; 63
stay in the published file, mostly fishing. Eight that share a name with another thing are kept apart (`EKILEX_OTHER`):
*stock* and *survey* of fish, *box*, *gear*, *discharge*. 76 names were dropped. Galician, which the glossary does not
cover, stays in the published file.

¹⁷ Added 2027-01-02 (`dec-add-meteoroloogia-et`), in Estonian, English and Russian. 1,607 concepts joined one of ours and
1,578 started their own, chosen by reading the unmatched names (`chosen.csv`). 1,532 stay in the published file: 726 have
no English name, and others are local winds, instruments of one maker, units and general physics. The links that the
Estonian or Russian names contradict, that rest on a single word, or that go through a synonym were read; the others with
nothing to compare join on an English name of several words and were not read one by one. 220 concepts are not loaded
(`EKILEX_SKIP`): everyday words (*cover*, *rate*, *order*) that the glossary has in another sense. 18 are kept apart
(`EKILEX_OTHER`): *spring*, the season; *shower*, of rain. 29 join a name that differs in spelling only (`EKILEX_SAME`).

shores and landforms, not biology, chemistry or general words. 942 stay in the published file. Definitions quoted from
other works are not published.

### The 34 languages

Since 2026-12-16 the glossary and the search lexicon cover the 34 languages of langid-32
(`registry/languages.csv`). Concepts with at least one lexicon term, in a local build:

| Language | Concepts | Language | Concepts | Language | Concepts |
|---|---:|---|---:|---|---:|
| Portuguese | 11,296 | Chinese, Simplified | 8,508 | Croatian | 8,068 |
| Finnish | 10,432 | Lithuanian | 8,334 | Maltese | 8,098 |
| Czech | 10,183 | Russian | 8,282 | Irish | 7,520 |
| Hungarian | 9,800 | Turkish | 8,274 | Catalan | 8,099 |
| Dutch | 9,484 | Latvian | 8,206 | Japanese | 3,807 |
| Estonian | 8,931 | Arabic | 8,298 | Korean | 5,279 |

Traditional Chinese: 1,127 concepts. Since 2026-12-24 (`dec-split-chinese-variants`) Chinese has two codes,
`zh-Hans` (Simplified, mainland vocabulary) and `zh-Hant` (Traditional, mostly Taiwanese vocabulary), because the
words differ as well as the script: *resolution* is 分辨率 or 解析度. langid-32 has one code, `zh`, for both.
Hong Kong vocabulary has its own code, `zh-Hant-HK` (1,040 concepts, OpenStreetMap only, `dec-add-hong-kong-chinese`):
*cable car* is 纜車 there and 大車廂纜車 in the Taiwanese file. Cantonese is not included.
OpenStreetMap supplies almost all the Traditional terms. Terms are never converted between the two.

IATE has no terms in the seven non-EU languages, and GEMET none in Japanese or Korean. None of
these 18 languages is in the acceptance test yet. The INSPIRE regulation is loaded in Croatian and Maltese
only; eight more languages wait for a run of `extract-inspire-reg.yml`, and it has no Irish
version. The INSPIRE registry gives the feature type names in those eight.

Totals (public build of 2026-12-17): 52,672 concepts, of which 6,322 ambiguous. Most dictionary entries reach no concept:
they are general vocabulary, kept for later linking.

## Linking

A concept is also marked ambiguous when an INSPIRE registry, CGI or EuroVoc entry can be compared
with the other sources in two or more languages and agrees in none (*canopy*: of a roof, of a
forest).

Two automatic methods, both recorded in `concept_entry.method`; both give candidates.

- **`english-exact`:** entries sharing a current English term (normalised) are grouped with
  union-find. A group is marked ambiguous when one source has several entries in it, since
  that source distinguishes senses the English word merges.
- **`icelandic-pivot`:** the Árni Magnússon dictionaries have no English. A dictionary sense
  attaches to a concept that holds the same Icelandic term (from LÍSA or GEMET, both curated per concept). A headword with one
  sense links directly; with several senses (counted across homograph entries), only a sense
  whose Icelandic gloss is itself a term of the concept links (*kort*, gloss *landakort* →
  map). Otherwise nothing links: *lag* is layer, song and manner, and linking all senses put
  *melodi* under *layer*. A concept that still receives several senses from one dictionary is
  marked ambiguous.

**Attach-only sources** join concepts that other sources start but never start one, so
general vocabulary does not become concepts: the English-Icelandic glossary 21.09 has 113,000
English items and would otherwise triple the concept count. Its pairs were accepted when
valid in any context, so one English word carries several senses (*layer*: lag, varphæna);
pairs scoring under 0.05 are dropped and the best-scored Icelandic term is preferred. It is
not used as the Icelandic pivot, which stays on LÍSA and GEMET terms. Attach-only can also be set
per entry: OpenStreetMap tags outside geographic families (amenity, shop, sport) attach but do not
start concepts.

**Search terms** (`term_type = 'search'`) are loose associations a source offers for searching,
such as OpenStreetMap's *ice* and *snow* for *glacier*. They are kept but never used for linking,
and the lexicon export leaves them out.

Ambiguous concepts serve keyword search (all their terms are tried) but not concept vectors.

**Keyword search across scripts** uses `tools/keywords.py`: Chinese and Japanese text is matched
by pairs of characters, Korean compounds on their inside, Arabic without its article and vowel
marks, Turkish ı as i, and Traditional Chinese characters as their Simplified forms. Known gaps:
Irish initial mutations (*contae*, *gcontae*), mainland against Taiwanese words where a source gives
only one, and short inflected words (*река*, *реки*).

## How a translation uses it

1. Route each segment: only source-language text goes to the model.
2. Protect code, file names and icon names.
3. Match GUI labels against `gui_label` and copy them exactly.
4. Find concepts in the segment and supply their target terms to the model.
5. Restore protected text and check that it all survived.

## GUI label sources

QGIS labels come from a pinned commit, recorded in
`published/qgis-gui/commit.txt`. The catalogues have no Greek, Slovenian or Nynorsk.
Numerus forms, unfinished strings, markup and strings over 120 characters are left out.

One label can have several translations, because QGIS uses the same English string in
different contexts: *Buffer* is also a text-halo setting in map labelling. Use the
`context` column to choose, and do not treat a label match as a term decision.

## Known limits

- Linking is exact English match, or Icelandic match for the Árni Magnússon dictionaries;
  sources sharing neither language with a concept do not connect.
- SNORRE is general standards vocabulary and makes up most concepts; only a small part is
  GIS.
- `reliability` values are not comparable between sources.
- Review decisions need a versioned store outside the rebuilt database. This is not
  built yet.
