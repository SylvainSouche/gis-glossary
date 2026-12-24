"""
chinese.py - tell Simplified from Traditional Chinese, and compare across the two.

The glossary keeps Chinese under two codes, zh-Hans (Simplified, mainland vocabulary) and zh-Hant
(Traditional, mostly Taiwanese vocabulary). Terms are never converted from one to the other: the words
differ too (resolution: 分辨率, 解析度). The character tables serve only to compare and to label text.
"""
from pathlib import Path


def _table(name):
    with open(Path(__file__).parent / "opencc" / name, encoding="utf8") as f:
        pairs = (line.rstrip("\n").split("\t") for line in f if "\t" in line)
        return {character: forms.split(" ") for character, forms in pairs}


def _common(character):
    """Is the character in GB 2312, the basic set of Simplified Chinese?"""
    try:
        return bool(character.encode("gb2312"))
    except UnicodeEncodeError:
        return False


_TO_SIMPLIFIED = _table("TSCharacters.txt")
_TO_TRADITIONAL = _table("STCharacters.txt")
_SIMPLIFIED_FORMS = {form for forms in _TO_SIMPLIFIED.values() for form in forms}
_TRADITIONAL_FORMS = {form for forms in _TO_TRADITIONAL.values() for form in forms}
# Kept as they are in Simplified names: 噁 in chemistry, 蘋 a water fern.
_KEPT = set("噁蘋")
# Characters seen in one script only. Rare ones, whose simplified form few fonts have (魟), do not count.
TRADITIONAL = {c for c, forms in _TO_SIMPLIFIED.items()
               if c not in forms and c not in _SIMPLIFIED_FORMS and _common(forms[0]) and not _common(c)} - _KEPT
SIMPLIFIED = {c for c in _TO_TRADITIONAL if c not in _TRADITIONAL_FORMS}
SIMPLIFY = str.maketrans({c: forms[0] for c, forms in _TO_SIMPLIFIED.items()})


def chinese_code(text):
    """zh-Hant for text with Traditional characters and no Simplified one, otherwise zh-Hans."""
    characters = set(text)
    return "zh-Hant" if characters & TRADITIONAL and not characters & SIMPLIFIED else "zh-Hans"
