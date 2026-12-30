#!/usr/bin/env python3
"""
extract_cauvin.py - publish the French-English cartography glossary of Colette Cauvin-Reymond (CC BY 4.0).

    python3 tools/extract_cauvin.py GLOSSARY.csv

The input is the text file attached to https://journals.openedition.org/cybergeo/38309 (same content as the
spreadsheet of doi:10.7910/DVN/KGZTIT). FIX holds what was corrected or split by hand, OUT what is kept in
the published table but not loaded, with the reason. Names are separated by " | ".
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHRASE = "phrase or fragment, not a term"
VERB = "general word"

# Line in the file: (French names, English names); None keeps what the file has.
FIX = {
    "Ajustement": (None, "fit | fitting"),
    "Analyse multidimensionnelle des proximités": (None, "multidimensional scaling | multidimensional scaling analysis"),
    "Angle d’azimut": (None, "azimuth viewing angle | azimuth angle"),
    "Angle de site": (None, "elevation angle | altitude angle"),
    "angles": ("angle", "angle"),
    "Antialiassage ou anticrenelage": ("anticrénelage | antialiassage", None),
    "Arbre (classification)": (None, "dendrogram | tree"),
    "Balayage d’extrusion": (None, "translational sweep | extrusion"),
    "Base de la carte, fond de carte": ("fond de carte | base de la carte", None),
    "Canevas des longitudes/latitudes": ("canevas des longitudes et latitudes | canevas", None),
    "Carte virutelle": ("carte virtuelle", None),
    "Cartogramme conservant/respectant le périmètre":
        ("cartogramme conservant le périmètre | cartogramme respectant le périmètre", None),
    "Cartogramme rectangulaire": (None, "rectangular cartogrammatic diagram | rectangular statistical cartogram"),
    "Cartographie automatique": (None, "computer cartography | automated cartography"),
    "Cartographie/représentation tridimensionnelle": ("cartographie tridimensionnelle | représentation tridimensionnelle",
                                                      "three dimensional mapping | three dimensional cartography"),
    "centre moyen": (None, "mean center | mean point"),
    "chaine": ("chaîne", None),
    "chemin de fer/voie ferrée": ("chemin de fer | voie ferrée", None),
    "Classification descendante": (None, "descending classification"),
    "Coefficient de regression": ("coefficient de régression", None),
    "Coefficient de ressemblance": (None, "resemblance coefficient"),
    "collecte (des données)": ("collecte des données", "data gathering | data collection"),
    "collecter (données)": (None, "to collect | to gather"),
    "couverture": (None, "layer | cover"),
    "disposition  vertical..": ("disposition verticale", "vertical alignment | vertical disposition"),
    "disposition spatiale": (None, "spatial pattern | pattern"),
    "Disque (disquette) souple": ("disque souple | disquette", None),
    "Donnée surfacique": (None, "area data | areal data"),
    "Données arrondies": (None, "rounded data | rounded raw data"),
    "Espaces libres": (None, "open spaces"),
    "Estompage": (None, "hill-shading | shaded relief"),
    "Etape – Phase": ("phase", None),
    "Exposition [terrain]": ("exposition | exposition du terrain", "aspect | terrain aspect"),
    "Généralisation": (None, "generalization | generalisation"),
    "habillage": (None, "map composition"),
    "Hypothèse (liée à une méthode comme la régression)": (None, "assumption | hypothesis"),
    "Iconique": (None, "pictorial | iconic"),
    "Illumination": (None, "illumination | illumination model"),
    "information (dans perte d')": ("perte d'information", "loss of information"),
    "Lancer (ou tracer) de rayon": ("lancer de rayon | tracer de rayon", None),
    "Limite supérieure de classe": (None, "upper class limit"),
    "majuscule": (None, "uppercase | caps"),
    "Matrice des correlations": ("matrice des corrélations", None),
    "Matrice ordonnable": (None, "seriated matrix | Bertin matrix"),
    "métadata": ("métadonnées", None),
    "Méthode [utilisant] la moyenne artihmétique": ("méthode utilisant la moyenne arithmétique", None),
    "Méthode des silhouettes": (None, "profile method"),
    "Moyennes emboitées": ("moyennes emboîtées", None),
    "nuage de points (à ne pas confondre avec semis de points)": ("nuage de points", "point scatter | scatter of points"),
    "Ombrage": (None, "shading | shading model"),
    "Recouvrement": (None, "overlay | overlapping"),
    "Répartition (à ne pas confondre avec distribution)": ("répartition", None),
    "Ré-ordonnancement": ("réordonnancement", None),
    "Seuils naturels/observés": ("seuils naturels | seuils observés", None),
    "signe": (None, "symbol | sign"),
    "signe graphique": (None, "graphical symbol | graphical sign"),
    "Symbole ou signe ponctuel": ("symbole ponctuel | signe ponctuel", "point symbol | point sign"),
    "Surface de tendance": (None, "trend surface"),
    "[Système de ] projection cartographique": ("projection cartographique | système de projection cartographique",
                                                "map projection | map projection system"),
    "Tableau de fréquences par classe/groupe":
        ("tableau de fréquences par classe | tableau de fréquences par groupe", None),
    "télédetection": ("télédétection", None),
    "Thème/sujet de la carte": ("thème de la carte | sujet de la carte", None),
    "tonalité -ton": ("tonalité | ton", None),
    "Tracé": (None, "drawing | tracing | trace"),
    "Traceur laser": (None, "laser-beam plotter | laser-plotter"),
    "Triangulation (pour interpolation linéaire)": (None, "triangulation"),
    "trop court'": ("trop court", None),
    "trop long'": ("trop long", None),
    "Vraie 3D": (None, "true 3D | true 3D representation"),
    "Yeux (dans l’interpolation)": (None, "bull's-eye | bull's-eye effect"),
}

OUT = {name: PHRASE for name in (
    "Arrangements de vues nombreuses", "base ponctuelle", "base surfacique", "Carte à voir",
    "Calculs des limites de classes pour la méthode des intervalles égaux",
    "Capacité limitée de l’œil humain pour différencier les nuances dans les signes surfaciques",
    "Chaque unité spatiale est remplacée par une forme geométrique simple (carrée ou cercle)",
    "Collecter des données adaptées", "Composer avec la nature", "[distribution/ variable] ordonnée",
    "Déterminer un nombre de classes/groupes satisfaisants/adaptés", "Enchaînement de vues multiples",
    "fixation (d'un doc sur une carte)", "L’erreur, écart total entre le résultat désiré et le résultat obtenu",
    "Le plus petit accroissement de la somme des carrés", "Méthodes pour déterminer les limites de classes",
    "Pour la description des cartes piézoplèthes", "Résoudre un problème", "Respecter une propriété",
    "Standardiser les données", "Sur le terrain", "Compléments à propos d'expression concernant quelques modèles")}
OUT |= {name: VERB for name in ("But (cartographie)", "révéler", "Harmoniser", "concertation", "destinataire")}
OUT |= {
    "Fil conducteur": "marked as doubtful by the author",
    "Logiciel libre": "free software is not freeware",
    "sapinière": "a stand of firs, not a pine tree",
    "Occupation du sol": "in current usage land cover, not land use",
}


def small(text):
    """Lower the first letter, unless the word is an acronym or a proper name."""
    first = text.split()[0] if text else ""
    return text if first[1:2].isupper() or first in ("Bertin",) or len(first) == 1 else text[:1].lower() + text[1:]


def main():
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        lines = [([cell.replace("\xa0", " ").strip() for cell in row] + ["", ""])[:3]
                 for row in csv.reader(f, delimiter=";", quoting=csv.QUOTE_NONE)]
    rows, seen, fixed = [], {}, set()
    for number, (french, english, comment) in enumerate(lines[3:], 4):
        if not french:      # a second name of the line above (see FIX), or one of the last lines, without French
            continue
        reason = OUT.get(french, "")
        new_french, new_english = FIX.get(french, (None, None))
        fixed |= {french} & (FIX.keys() | OUT.keys())
        qualifier = ""
        if new_french is None:
            found = re.search(r"\(([^)]*)\)", french) if not reason else None
            qualifier = found[1].strip().lower() if found else ""
            new_french = re.sub(r"\s*\([^)]*\)|\s*\[[^]]*\]", "", french).strip() if not reason else french
        if new_english is None:
            new_english = re.sub(r"\s*\([^)]*\)|\s*\[[^]]*\]", "", english).strip() if not reason else english
        names = [" | ".join(small(re.sub(r"\s+", " ", n).replace("’", "'")) for n in side.split(" | "))
                 for side in (new_french, new_english)]
        names[1] = re.sub(r"\b(?!Bertin)[A-Z][a-z]+", lambda m: m[0].lower(), names[1]) if not reason else names[1]
        same = (names[0], names[1], qualifier)
        if same in seen and not reason:
            reason = f"repeats line {seen[same]}"
        seen.setdefault(same, number)
        comment = "= remplissage" if comment == "#NOM?" else comment
        rows.append([number, *names, qualifier, comment, reason])
    unknown = (FIX.keys() | OUT.keys()) - fixed
    assert not unknown, unknown
    with open(ROOT / "published/cybergeo-cartography/cartography_terms.csv", "w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["line", "fr", "en", "context", "comment", "left_out"])
        writer.writerows(rows)
    print(len(rows), "lines,", sum(bool(r[-1]) for r in rows), "left out")


if __name__ == "__main__":
    main()
