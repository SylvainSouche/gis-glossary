"""Publish the terms chosen from the ATS Lexicon of the Antarctic Treaty Secretariat (CC BY 4.0).

Of 3,180 terms, those on ice, landforms, geology, the sea, weather, surveying, navigation and protected areas were
chosen by reading the names. Left out: places, species, anatomy, treaties, committees, ships' equipment, general words.
Every kept name was read; those that name another thing are marked in CHOSEN, a Russian "crest" that is a cross for one.
Input: cache/ats/ats.json, from tools/fetch_ats.py.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALIGNED = 3164
# Number of each chosen term, with the languages whose name is wrong, truncated or describes instead of naming.
CHOSEN = """
8 29 195 263 323 324 337 406:ru 454 459 543 558 572:ru 577:es 628:ru 683:ru 695 707 721 736 756 780 782:ru 824 831 848
856 868 887:ru 876 893:ru 930 931 934 972 1080 1081 1082 1094:ru 1128 1133 1141 1201 1238 1242 1245:ru 1275 1288 1297
1304 1307 1319 1328 1331 1333 1353 1354:fr 1355:fr 1382 1396 1401 1450 1458 1515 1528 1605 1607 1689 1726 1730 1783
1795 1815 1845 1854 1859 1862 1879 1882 1888 1890 1902 1975 1976:fr 1981 2013 2060 2080 2103 2110 2117 2143 2146
2177:ru 2183 2190 2260 2265 2287 2299 2321 2323 2377 2378 2420:ru 2422:fr 2471 2475 2489 2495 2518 2520 2526:ru 2528
2535 2549 2569 2579:ru 2597:ru 2608 2612 2635 2639 2661 2662 2665:ru 2666 2781:ru 2826 2835:ru 2843:ru 2853:ru 2870
2895 2900 2902 2913 2935 2962 2994:ru 3003 3006 3011 3031 3056 3063 3067 3071 3072 3073 3075 3089 3102 3104 3109 3145
3167:es
304 451 475:fr 501:fr 563 639:es,ru 682 698 835:fr 883 969 971 1006 1010 1019:es,ru 1214 1260 1269:ru 1301:es 1317:fr
1318:ru 1340 1374:es 1425 1476:fr,ru 1498 1517 1544:fr 1546 1547 1555 1560:es 1589:ru 1659 1687 1716:ru 1720 1721 1806
1818 1828 1880:ru 1881:fr,ru 1883:ru 1884 1971 2003 2067 2087:ru 2120 2171 2201 2218:ru 2300 2339:es,ru 2344 2350 2403
2513:ru 2519 2609:ru 2611 2613:es 2617 2650 2743 2744 2746 2857:fr 3004 3015 3066 3108 3153 3162:fr
637 638 640:ru 855 994:fr 1031:es 1122 1164:ru 1166 1296 1299 1300 1302 1303:ru 1305:ru 1376:fr,ru 1459 1516 1520 1521
1522 1523:ru 1527:ru 1530:ru 1531 1538:ru 1549 1236:ru 1240:ru 1246:fr 1276 1712:es 1899:fr 1934:ru 1956 1979 2085 2093
2166 2192:fr 2257 2288:ru 2332:es 2413:ru 2365 2435:ru 2434 2479 2521:ru 2522:ru 2576 2643:es,fr 2645 2651:ru 2652
2671 2778 2779 2888 2891 2904 2905:es,ru 3172
270 309 345 346 420 433 452:ru 486:ru 491 492 497 534 630 680 734 920:ru 1000:ru 1014 1061:es 1139:ru 1145 1160
1173:ru 1199 1257 1270 1271 1285:fr 1287 1341 1356 1371:ru 1481 1511:fr 1574:ru 1602 1736 1737 1738 1777 1786 1827:ru
1898 1907 1908 1909 1912 1914 1930 1940 2134 2135:ru 2178 2179 2180 2195 2209 2225 2322:es,ru 2327:ru 2335 2425:fr 2428
2429 2430:fr,ru 2431:es 2543 2544 2545 2575 2658:ru 2801:ru 2815 2823 2871 2951 2963:fr 2970 2971 3030 3032 3033:fr,ru
3034:ru 3083:es 508
306:ru 411 465 561 575 576 633 764 838:ru 839:ru 840:ru 841:ru 910 911 938 939:ru 950 951 1233 1358 1399 1416:ru 1453
1454:ru 1455:ru 1460 1501:ru 1692 1778 1787:ru 1816 1817 1871:ru 1872:ru 1878 1887 1889 1891:ru 1917 1941 1950:ru
1983:ru 1997:ru 1998 2015:ru 2045 2088 2154 2169:es 2170:es 2172:es 2173 2189 2234 2346 2353 2388 2472 2478 2550 2551
2558 2570:ru 2571 2591:ru 2592:ru 2718 2719 2720 2721:ru 2726:es 2730 2731 2732:fr 2733:ru 2742 2751 2775 2782 2791
2818:ru 2824 2842:ru 2897:es 2898 2903 2961 3064 3065 3068 3069 3070 3074:ru 3076:ru 3095:fr 3103 3106 3110 3163:ru
3164:ru
278:ru 288 305 361 498 499 684 980 1023 1041:ru 1042:ru 1043 1044 1363:es 1375 1400 1509 1510:ru 1620:ru 1621 1978:es,ru
1980 1982 2002 2222:ru 2331 2351 2542 2673 2821:ru 2827:ru 2875 2876 2937 2958 2977 3016
405:ru 455 461 474 540:es 730:ru 889 917 968 1040 1877 1708 2247 2314:es 2330:ru 2619:es 2664:ru 2698 2817 2819:ru 2822
2934:es 2997
6 9 36 109 390 528:ru 745 746 1028 1078:fr 1143:fr,ru 1449 1464 1534 1568 1586 1961 1963:fr 2480:es 2529:fr 2584:fr,ru
2590:ru 2786 2878 3047
"""
# Spelling, stray marks and bracketed remarks.
FIX = {
    (969, "fr"): "unité Dobson", (1720, "fr"): "projection conique de Lambert",
    (1806, "fr"): "rayonnement de grandes longueurs d'onde", (1340, "fr"): "gneiss", (1122, "fr"): "limite d'extension de la glace de mer",
    (1164, "en"): "firn", (1164, "es"): "neviza", (1236, "en"): "freeze-thaw action", (1522, "es"): "núcleo de hielo",
    (2288, "en"): "pressure ridge", (2905, "fr"): "falaise de glace de marée", (680, "es"): "calcopirita",
    (1827, "es"): "máfica", (2971, "es"): "ultramáfica", (2195, "en"): "peridotite", (2195, "es"): "peridotita",
    (2322, "en"): "pyroxene gneiss", (2658, "es"): "pedogénesis|formación del suelo",
    (2871, "en"): "tephrochronology", (2871, "es"): "tefrocronología", (2871, "fr"): "téphrochronologie",
    (2963, "en"): "tuffaceous sandstone", (2970, "ru"): "типичное местоположение",
    (576, "es"): "zona de rotura|zona de surf", (841, "fr"): "hauteur crête-à-creux",
    (1233, "ru"): "аномальная волна", (1501, "en"): "Huygens principle", (1501, "es"): "principio de Huygens",
    (1501, "fr"): "principe de Huygens", (1778, "fr"): "limite d'angle de crête",
    (1887, "fr"): "niveau moyen d'une rivière", (1998, "fr"): "indice d'étroitesse du spectre",
    (2791, "fr"): "théorie des fonctions de courant", (3065, "ru"): "волновой климат",
    (3103, "es"): "corriente de viento|corriente eólica", (3106, "fr"): "transfert d'énergie du vent aux vagues",
    (684, "fr"): "cartographie", (498, "en"): "bathymetric", (498, "ru"): "батиметрическая",
    (2002, "en"): "national hydrographic offices", (2002, "es"): "servicios hidrográficos nacionales",
    (2002, "ru"): "национальные гидрографические службы", (2673, "es"): "perfil de sondeo",
    (2876, "ru"): "наземные гиперболические системы", (917, "fr"): "appauvrissement de la couche d'ozone",
    (1040, "en"): "El Niño-Southern Oscillation", (1040, "es"): "El Niño/Oscilación Sur",
    (1040, "fr"): "El Niño/Oscillation australe", (1040, "ru"): "Эль-Ниньо-Южная осцилляция",
    (2619, "ru"): "поглотитель парниковых газов", (2878, "es"): "reclamaciones territoriales|reivindicaciones territoriales",
    (3047, "fr"): "site d'élimination des déchets", (934, "fr"): "diorite",
    (1081, "fr"): "management environnemental|gestion environnementale", (1333, "fr"): "système de positionnement universel",
    (1396, "es"): "barranco|cauce", (1401, "ru"): "местообитание|среда обитания", (2080, "fr"): "marée noire|pollution pétrolière",
    (2117, "ru"): "обнажения горных пород", (2218, "fr"): "lave en coussins|lave en coussin",
    (2265, "ru"): "пруд|водоем", (2420, "es"): "cerro|cresta", (911, "fr"): "longueur d'onde en eau profonde",
    (1242, "fr"): "eau douce", (1890, "fr"): "niveau moyen d'eau", (3075, "fr"): "longueur d'onde", (1859, "ru"): "марш"}
PROPER = {278, 306, 633, 968, 969, 1501, 1720, 1917}  # English names that start with a proper noun


def names(key, language, text):
    """Split the alternatives of a cell, without bracketed remarks; lower the capital of a common name."""
    text = re.sub(r"\s*[(\[][^)\]]*[)\]]", "", FIX.get((key, language), text))
    for name in text.split("|"):
        name = " ".join(name.split()).replace("’", "'").strip(" ?")
        if name[1:].islower() and not (language == "en" and key in PROPER):
            name = name[0].lower() + name[1:]
        if name:
            yield name


def main():
    lexicon = json.loads((ROOT / "cache" / "ats" / "ats.json").read_text(encoding="utf-8"))
    out = ROOT / "published" / "ats-lexicon"
    out.mkdir(parents=True, exist_ok=True)
    chosen, rows = {}, []
    for item in CHOSEN.split():
        key, _, dropped = item.partition(":")
        if int(key) in chosen:
            raise SystemExit(f"{key} is listed twice")
        chosen[int(key)] = dropped.split(",")
    for key, dropped in sorted(chosen.items()):
        for language, terms in lexicon["terms"].items():
            if language != "en" and key > ALIGNED:
                original = (lexicon["links"][str(key)].get(language) or [None, ""])[1]
            else:
                original = terms.get(str(key), "")
            if language in dropped or not original:
                continue
            for position, name in enumerate(dict.fromkeys(names(key, language, original))):
                rows.append((key, language, name, "term", "unknown" if position else "preferred",
                             original if name != original else ""))
    unused = {key for key, language in FIX if key not in chosen or language in chosen[key]}
    if unused:
        raise SystemExit(f"corrections of names not published: {unused}")
    with open(out / "terms.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("key", "language", "text", "type", "status", "original"))
        writer.writerows(rows)
    print(len(chosen), "concepts,", len(rows), "terms,", sum(len(d) for d in chosen.values() if d != [""]), "names dropped")


if __name__ == "__main__":
    main()
