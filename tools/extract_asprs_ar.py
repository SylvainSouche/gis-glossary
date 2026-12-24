"""Select the English-Arabic pairs of the ASPRS Glossary of the Mapping Sciences that corpus vetting supports.

Usage: extract_asprs_ar.py VERDICTS.csv OUTPUT.csv

VERDICTS.csv is the private result of the vetting (cache/vetting, not versioned). Only rows found in Arabic
technical texts in the right context and meaning are kept. Vowel marks are removed. Where the source gives
several Arabic forms or an inverted one, FORMS keeps those the texts use, in natural order.
"""
import csv
import re
import sys

FORMS = {
    25: "دقة", 93: "زاوية السقوط", 112: "شذوذ", 159: "محور بصري", 169: "خلفية",
    181: "بارومتر|مقياس الضغط الجوي", 263: "معايرة", 269: "آلة تصوير جوية", 304: "رسم الخرائط",
    396: "كنتور", 402: "تحكم", 432: "نسخة", 462: "بيانات|معطيات", 593: "تحسين الصورة", 635: "مجال",
    672: "بؤرة", 710: "جيوديسيا", 715: "إحداثيات جغرافية", 765: "حقيقة أرضية", 791: "هرتز",
    921: "خط الطيران|مسار الطيران", 974: "خريطة كنتورية", 977: "خريطة ذات مقياس رسم كبير",
    982: "مسقط الخريطة", 1004: "خط الطول", 1132: "بانوراما", 1197: "صورة فوتوغرافية",
    1216: "تصوير فوتوغرافي|تصوير ضوئي", 1224: "فوتون", 1334: "شعاعي", 1347: "راديومتر",
    1379: "انعكاسية", 1429: "مقياس الرسم", 1450: "مستشعر|جهاز استشعار", 1493: "بصمة طيفية",
    1536: "إستريوسكوب", 1561: "مسح", 1676: "فيديو", 1696: "وزن", 1289: "نقطة رئيسية", 1669: "رأسي", 1705: "الأشعة السينية|أشعة إكس",
}
# The usual spelling or form, where the source's differs.
RESPELLED = {
    571: "طاقة كهرومغناطيسية", 575: "طيف كهرومغناطيسي", 1500: "طيف كهرومغناطيسي", 712: "إحداثيات جيوديسية",
    913: "تشوه العدسات", 985: "خريطة طبوغرافية", 1618: "خريطة طبوغرافية", 1619: "طبوغرافيا",
}
LEFT_OUT = {
    50, 1331,  # vertical aerial photograph, synthetic aperture radar: the texts support part of the phrase only
    1711,  # zenith: the same Arabic word is also given for azimuth
    # The glossary's concept with this English name mainly has another sense:
    42, 210, 542, 635, 681, 1009, 1554, 1622,  # aerial, binary, displacement, field, frame, meter, strip, track
}


def natural(english):
    """Drop a trailing bracket and turn 'Map, contour' into 'Map contour' the right way round."""
    text = re.sub(r"\s*\(.*?\)", "", english).strip()
    match = re.fullmatch(r"([^,]+), ([^,]+)", text)
    if match:
        text = f"{match[2]} {match[1]}"
    return text[0] + text[1:].lower() if not re.match(r"[A-Z]-|[A-Z]{2}|Y ", text) else text


def main(verdicts, output):
    pairs = {}
    with open(verdicts, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            number = int(row["aspr_no"])
            if row["verdict"] not in ("confirmed", "spelling variant") or number in LEFT_OUT:
                continue
            forms = RESPELLED.get(number) or FORMS.get(number) or re.sub(
                "[\u064b-\u0652\u0670\u0640]", "", row["asprs_arabic"]).strip()
            for form in forms.split("|"):
                pairs.setdefault((natural(row["english"]).capitalize() if "," in row["english"]
                                  else natural(row["english"]), form), number)
    with open(output, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["number", "english", "arabic", "form"])
        for (english, arabic), number in sorted(pairs.items(), key=lambda item: item[1]):
            writer.writerow([number, english, arabic, "usual spelling" if number in RESPELLED else "as printed"])


if __name__ == "__main__":
    main(*sys.argv[1:])
