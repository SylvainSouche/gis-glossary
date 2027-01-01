#!/usr/bin/env python3
"""
extract_termframe.py - publish karst terms in English, Slovenian and Croatian from TermFrame (CC BY 4.0).

    python3 tools/extract_termframe.py TermFrame-terms-defs.csv

The file is in TermFrame.zip, http://hdl.handle.net/11356/1463. TermFrame collects its terms from publications, so a
concept may mix several things. Only the concepts of KEEP are published, chosen by reading the 289 that have names in
two languages or more. KEEP gives the English names, in the singular, and after "-" the Slovenian or Croatian names
dropped: another concept, a misspelling, a plural. Definitions, quoted from the publications, are left out.
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "published" / "termframe-karst" / "terms.csv"
KEEP = """
A1.0001 cirque-doline
A1.0002 dry valley - zakrasela dolina
A1.0003 grike | gryke | cutter - škraplje | lašti | škraplja | škrape
A1.0004 karren - splitkarren
A1.0005 karst depression
A1.0006 karst window
A1.0007 konta
A1.0009 doline | sinkhole - kraška dolina | dolina
A1.0011 cenote
A1.0017 polje | karst polje - kraško pollje | unutrašnja dolina
A1.0020 collapse doline | collapse sink - kukava | koleševka | kolapsna dolina | japaga
A1.0032 solution runnel
A1.0034 pinnacle karst | arete karst
A1.0035 fenglin
A1.0043 blind valley
A1.0046 fengcong
A1.0048 steephead | pocket valley - litica čela doline
A1.0049 uvala
A1.0050 rillenkarren
A1.0064 kamenitza | solution pan | opferkessel | tinajita - škavnice | žrtveno udubljenje | zdjela otapanja
A1.0067 bogaz
A1.0069 clint
A1.0078 rinnenkarren
A1.0079 spitzkarren
A1.0085 karst bridge
A1.0087 karst margin plain | karstrandebene
A1.0088 karst plain - ravnik | krški plato | ravnjak
A1.0089 karst valley
A1.0095 solution pipe
A1.0097 turlough
A1.0172 kluftkarren
A2.0001 bedding-plane cave
A2.0002 cave - speleološki objekt | điot
A2.0005 pothole | abime - jama/sl
A2.0006 speleothem - speleothem
A2.0009 sea cave | littoral cave
A2.0010 flank margin cave
A2.0021 cave system
A2.0023 soda straw | straw stalactite - makaroni
A2.0024 helictite | eccentric stalactite
A2.0025 cave pearl - pizolit
A2.0026 stalactite
A2.0029 stalagmite
A2.0030 static cave - aerološki statilna spilja
A2.0037 moonmilk | moon milk
A2.0038 cave passage
A2.0039 unroofed cave
A2.0040 active cave - vodna jama | rečna jama
A2.0044 cave coral - čebulaste tvorbe | sferične tvorbe
A2.0046 column | pillar - stalagmat
A2.0047 curtain | drapery
A2.0051 dry cave | dead cave
A2.0053 fault cave
A2.0055 gypsum flower | cave flower | oulopholite
A2.0057 ice cave
A2.0060 live cave
A2.0062 outflow cave | effluent cave
A2.0067 show cave
A2.0068 siphon
A2.0069 speleogen
A2.0071 through cave | natural tunnel
A2.0074 vermiculation - hieroglifi
A2.0082 boxwork
A2.0083 calcite bubble - kalcitni mjehurići
A2.0097 conulite
A2.0100 crystal cave
A2.0104 fissure cave
A2.0106 foiba
A2.0111 heligmite - speleofakt
A2.0112 inflow cave | influent cave
A2.0118 mud stalagmite
A2.0125 rock shelter - poljama | pećina
A3.0001 estavelle - občasni izvir | občasni ponor
A3.0004 karst spring - vrelo | izvor
A3.0005 swallow hole | ponor | stream sink | swallet - ponikva | katavatron | ponikev | žderilo | katavothra
A3.0006 resurgence - izviranje
A3.0007 exsurgence
A3.0011 karst water
A3.0013 cave spring
A3.0016 vauclusian spring
A3.0023 karst lake
A3.0026 lost river | sinking creek
A3.0029 rimstone pool - ponvica
A3.0033 submarine spring
A3.0034 subterranean river
B0.0005 dolomitization
B1.0003 cave roof collapse - udor | urušavanje
B1.0004 cave breakdown - urušna špilja
B2.0001 suffosion
B2.0011 mischungskorrosion
B4.0001 karstification - skrasevanje | vkraševanje
B4.0002 speleogenesis
C1.0003 contact karst
C1.0004 endokarst
C1.0005 epikarst | subcutaneous zone
C1.0007 fluviokarst - fluviokraško površje | Fluviokras
C1.0009 karst
C1.0016 hydrothermal karst
C1.0018 exokarst
C1.0020 pseudokarst
C1.0021 thermokarst
C1.0022 holokarst - holokarst
C1.0026 phreatic zone
C1.0027 palaeokarst | paleokarst | fossil karst
C1.0033 epiphreatic zone - poplavna cona
C1.0034 bare karst | naked karst | denuded karst
C1.0035 polygonal karst
C1.0036 relict karst
C1.0038 subjacent karst - donji krš
C1.0039 syngenetic karst
C1.0040 tower karst | turmkarst
C1.0041 vadose zone - areacijska cona | vadozna voda
C1.0042 buried karst
C1.0043 cockpit karst
C1.0044 cone karst
C1.0045 covered karst
C1.0046 crevice karst
C1.0047 exhumed karst
C1.0048 glaciokarst - glaciokraško okolje | glaciokraško območje | Glaciokras | polukuglasti krš
C1.0049 karst barre
C1.0052 merokarst
C1.0053 microkarst
C1.0054 zone of aeration
D1.0001 aragonite
D1.0005 flowstone - sigaste tvorevine | sigovina
D1.0013 halocline
D1.0015 cave cotton
D1.0020 travertine
D1.0045 dripstone - kamen kapanja
D1.0049 natural bridge
D1.0050 percolation water
D1.0051 phreatic water - freatični vodni tok | temeljnica
D1.0063 calcite - kalcijev karbonat
D1.0072 limestone pavement - škrapljišce | vapnenačka kaldrma | griža | kamenjara
D1.0078 rimstone dam | rimstone barrier | gour
D3.0002 secondary porosity
E2.0010 biospeleology
E2.0013 speleology
"""


def main():
    names = defaultdict(lambda: defaultdict(dict))  # a dict keeps the order
    for row in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"), delimiter=";"):
        names[row["ID"]][row["language"].lower()][(row["definiendum"] or "").strip()] = None
    rows = []
    for line in KEEP.strip().split("\n"):
        key, rest = line.split(" ", 1)
        english, _, dropped = rest.partition(" - ")
        dropped = set(filter(None, dropped.split(" | ")))
        seen = {n for language in ("sl", "hr") for n in names[key][language]}
        if {d.split("/")[0] for d in dropped} - seen:
            sys.exit(f"{key}: not in the source: {dropped}")
        rows += [{"key": key, "language": "en", "text": text} for text in english.split(" | ")]
        kept = [{"key": key, "language": language, "text": text} for language in ("sl", "hr")
                for text in names[key][language] if text and not {text, f"{text}/{language}"} & dropped]
        if not kept:
            sys.exit(f"{key}: no Slovenian or Croatian name left")
        rows += kept
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len({r["key"] for r in rows}), "concepts;", dict(Counter(r["language"] for r in rows)), "terms")


if __name__ == "__main__":
    main()
