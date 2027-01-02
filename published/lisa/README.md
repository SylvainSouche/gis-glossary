# LÍSA word list

`lisa_terms.csv` holds the term pairs extracted from this resource by `tools/extract_lisa.py`.
Credit and source are in [ATTRIBUTION.md](ATTRIBUTION.md).

## The resource

*Orðalisti LÍSU* is the Icelandic GIS word list of **LÍSA – samtök um landupplýsingar á
Íslandi** (the Icelandic association for geographic information), compiled by its terminology
committee, **Orðanefnd LÍSU**. It is the most complete Icelandic GIS terminology we have found.

| Edition | Link |
|---|---|
| Icelandic–English, 6th edition, 2015 (PDF) | <https://landupplysingar.is/wp-content/uploads/2025/07/LISA-ISL-EN-6utg-2015-1-14-1.pdf> |
| English–Icelandic, 6th edition, 2015 (PDF) | <https://landupplysingar.is/wp-content/uploads/2025/07/LISA-EN-ISL-6utg-2015-1-14.pdf> |
| Icelandic–English, web page | <https://landupplysingar.is/index.php/ordalisti-islenska-enska/> |

- LÍSA: <https://landupplysingar.is/>
- Word lists page: <https://landupplysingar.is/index.php/ordalistar/>
- The page also points to the term bank of the Icelandic Language Institute (Orðabanki
  Íslenskrar málstöðvar): <http://www.ordabanki.hi.is/wordbank/search>

## How the project uses it

Only term pairs: the Icelandic headword, its synonyms and the English equivalent, about 9,000
pairs from the Icelandic–English edition, with no definitions or other text. In the glossary
they give Icelandic terms to GIS concepts and act as the bridge from English to the
Árni Magnússon Institute dictionaries (Danish, Norwegian, Swedish, French, Polish). In the
[search acceptance test](https://github.com/SylvainSouche/gis-glossary-embed/blob/main/docs/evaluations/embedding-tests.md), English searches found
Icelandic metadata records only when these terms were included.

## Licence

No licence is stated on the site or in the PDFs, so we asked LÍSA whether the term pairs may be
redistributed in an open glossary, suggesting CC BY 4.0 or CC BY-SA 4.0. They answered in
December 2026:

- **Terms of use:** "The list is open to everyone." They named no formal licence. This project
  treats the list as compatible with CC BY-SA 4.0.
- **Edition:** 2015 is the latest.
- **Format:** LÍSA only has it as a PDF.
- **Icelandic Term Bank:** "It's open."
- **Credit:** LÍSA, organisation for geographical information in Iceland.

See [docs/licensing.md](../../docs/licensing.md).
