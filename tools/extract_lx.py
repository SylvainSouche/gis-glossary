#!/usr/bin/env python3
"""
extract_lx.py - publish Korean-English pairs of the LX cadastral glossary (지적용어 정보).

The file (https://www.data.go.kr/data/3049576/fileData.do, CSV in CP949) writes the English inside the
definition, after [영]. Definitions are not kept. Usage: extract_lx.py FILE.csv
"""

import csv
import re
import sys
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "published" / "lx-cadastral" / "lx_terms.csv"
# Clear misspellings, and terms run together in the source (| separates them).
REPAIRS = dict(line.split(" = ") for line in """\
andMapping = and Mapping
Autical = Nautical
Pladtics = Plastics
Greeenwich = Greenwich
haif interval = half interval
appraisal evalution = appraisal evaluation
DistanceRange = Distance|Range
Kilometre-post distancemark = Kilometre-post|distance mark
pole pointnodalcenter = pole point|nodal center
Angle of slope.Inclination = Angle of slope|Inclination
Meridi n = Meridian
Systematic errorConstant = Systematic error
Angle of elevationAltitude = Angle of elevation|Altitude
surveying. Control survey = surveying|Control survey
Swiched = Switched
Allowable error tollerance = Allowable error|tolerance
Coeffection = Coefficient
optical centring device optical plumment = optical centring device|optical plummet
GoodeS = Goode's
Internationl = International
Projection U.T.M = Projection
Dtum = Datum
Travere = Traverse
photograpuy = photography
mesurement = measurement
instrument Projectionszentrum = instrument
projeection = projection
equal - area projrction = equal-area projection
LANDSATNASA = LANDSAT
randon = random
strechter = stretcher
reclamationine = reclamation
acrage = acreage
Esthetic area aesthetic area = Esthetic area|aesthetic area
azimuthDirection Angle = azimuth|Direction Angle
Repition = Repetition
ellipsoid Bessel's spheroid F.W Bessel = ellipsoid|Bessel's spheroid
Displacebung = Displacement
quadriaterals = quadrilaterals
PartitionSubdivision of lot division of land = Partition|Subdivision of lot|division of land
Beam compasses trammei = Beam compasses|trammel
trianmgulator = triangulator
upper mtion movement of upper plate = upper motion|movement of upper plate
Reconnaissance.Point = Reconnaissance|Point
deepth = depth
Verticalm distances = Vertical distances
Shrinkage contration = Shrinkage|contraction
Sterogram = Stereogram
errer = error
instrumentst r oscopique = instrument
Stereophotograph.stereoscopic Photogrphs = Stereophotograph|stereoscopic Photographs
Abney hand level Clinometer = Abney hand level|Clinometer
ASCII American Standard Code for Information InterchangeASCII = American Standard Code for Information Interchange
Graduated staffgauge water gauge = Graduated staff|water gauge
QuantizeoringPCM = Quantizing
Eckerrt = Eckert
Epock = Epoch
ephemerisalmanac = ephemeris|almanac
verhier = vernier
AutographA7 Wild = Autograph
drainage basin river basinwatershed = drainage basin|river basin|watershed
EthernetDECINTELXEROX = Ethernet
Refernce = Reference
freqency = frequency
intergrated phase difference sessin = integrated phase difference
infraed = infrared photograph
PlottingDevelopment = Plotting|Development
foreward = forward
intege bias = integer bias
land garding = land grading
supplimentary = supplementary
signal erectionconstruction of target = signal erection|construction of target
logitudinal levelingprofile leveling = longitudinal leveling|profile leveling
calculiation = calculation
Quasear quasi Steller Object = Quasar|quasi Stellar Object
grarity = gravity
technolog = technology
revision of mapL = revision of map
Land categoryland category change = Land category|land category change
ground heigt height of level = ground height|height of level
porcel = parcel
latilude = latitude
terrestrial magnetismgeomagnetic = terrestrial magnetism
cross-staffsquare = cross-staff
Pen and ink drawingpen = Pen and ink drawing
gutterstreet drain = gutter|street drain
Drawing boardplanetable = Drawing board|plane table
Signal targetMeasuring Mark = Signal target|Measuring Mark
clothoide = clothoid
kinemtic positoning = kinematic positioning
Calenda = Calendar
paninfra = pan-infra
FAX. facsimile = facsimile
Defleation angleArgument = Deflection angle|Argument
Eccentricitye = Eccentricity
econtricity = eccentricity
curvatur = curvature
parellel = parallel
follpy disc = floppy disc
ps picosecond = picosecond
River surveyinghydrographic survey = River surveying|hydrographic survey
Sidercal = Sidereal
Herron = Heron
Hay ford = Hayford
Allotted land epllotted land = Allotted land|replotted land
allocation of replotted land land transaction = allocation of replotted land|land transaction
work station W/S = work station
dimentional = dimensional
simulated emission = stimulated emission""".splitlines())
# Too damaged to say what was meant, or not English.
LEFT_OUT = re.compile(r"converterIn|enkyokusen|StandardGPS|Baeley|avertence|Perspection|Azimuthed|Arudel|Wole"
                      r"|Facent|Difference between|developmentplotting|Error Source|^Block|informationized|^Ler$")


def english_terms(definition):
    found = re.search(r"\[?\s*영\s*\]\s*([^가-힣\[\]一-鿿]*)", definition)
    if not found or not re.search("[A-Za-z]{2}", found[1]) or LEFT_OUT.search(found[1]):
        return []
    text = re.sub(r"\s+", " ", found[1].replace("`", "'")).strip()
    text = re.sub(r"(?<=[A-Za-z])GPS;?$", "", text)          # first word of the definition, glued on
    if not re.search(r"(System 1984|[ /][A-Z]\d( band)?)$", text, re.I):
        text = re.sub(r"(?<=[A-Za-z]) ?[\d①ⓛλ~%=][\d①ⓛ~%= \-]*$", "", text)
    text = text.replace("ⓛ", "").replace("latitudeφa", "latitude").strip(" .;,")
    for wrong, right in REPAIRS.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(wrong)}(?![A-Za-z])", right, text)
    terms = []
    for part in text.split("|"):
        words = part.split()
        first = [w.lower() for w in words].index(words[-1].lower())
        if 1 <= first < len(words) - 2:                       # bed town residential town
            terms += [" ".join(words[:first + 1]), " ".join(words[first + 1:])]
        else:
            terms.append(part.strip())
    return terms


def main():
    rows, seen = [], set()
    for row in csv.DictReader(open(sys.argv[1], encoding="cp949")):
        korean = re.sub(r"\s+", " ", re.sub(r"\[.*?\]", "", row["예전용어"])).strip()
        if not re.search("[가-힣]", korean):
            continue
        for term in english_terms(row["정의"]):
            if (korean, term.lower()) not in seen:
                seen.add((korean, term.lower()))
                rows.append((korean, term))
    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("korean", "english"), *rows])
    print(len({r[0] for r in rows}), "terms,", len(rows), "pairs")


if __name__ == "__main__":
    main()
