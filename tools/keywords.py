"""
keywords.py - split text into comparable words, for keyword search across the target languages.

words() drops case and accents, and treats each script as it needs:
- Chinese characters and Japanese kana have no spaces between words: each character is a word.
  Voicing marks stay (ga and ka are different letters). Traditional characters are compared as
  Simplified ones; different words (解析度, 分辨率) still need the glossary.
- Hangul syllables stay whole (accent removal would split them into letters).
- Turkish dotless i is written i, so İ, I, ı and i all match.
- Arabic loses its short vowels, hamza carriers and tatweel, ta marbuta is written as ha, and
  the article and the particles fused to it are cut off.

index_words() turns runs of single Chinese or Japanese characters into pairs, so a search for a
four-character term needs its characters side by side, not just somewhere in the text.
"""
import re
import unicodedata

from chinese import SIMPLIFY

CJK = "々〇぀-ゟ゠-ヿ㐀-䶿一-鿿豈-﫿\U00020000-\U0003ffff"
TOKEN = re.compile(f"[{CJK}]|[^\\W{CJK}]+")
IS_CJK = re.compile(f"[{CJK}]")
KEEPS_MARKS = re.compile("[぀-ヿ가-힣]")
HANGUL = re.compile("[가-힣]")
ARABIC_ARTICLE = re.compile("^(?:[وفبك]?ال|لل)(?=[ء-ي]{3})")
FOLD = str.maketrans({"ı": "i", "ة": "ه", "ى": "ي", "ـ": None})


def fold(text):
    text = "".join(
        c if KEEPS_MARKS.match(c) else
        "".join(d for d in unicodedata.normalize("NFD", c) if unicodedata.category(d) != "Mn")
        for c in unicodedata.normalize("NFC", text))
    # Lower-casing İ leaves a combining dot: the accent pass above has already reduced it to I.
    return text.lower().translate(FOLD).translate(SIMPLIFY)


def words(text):
    return [ARABIC_ARTICLE.sub("", w) for w in TOKEN.findall(fold(text))]


def index_words(tokens, query=False):
    """Pair up runs of Chinese or Japanese characters. A text also keeps the last character of
    each run, so that every character starts some word and one-character terms can be found."""
    out, run = [], []
    for token in [*tokens, ""]:
        if IS_CJK.fullmatch(token):
            run.append(token)
            continue
        out += [a + b for a, b in zip(run, run[1:])]
        if run and (not query or len(run) == 1):
            out.append(run[-1])
        run = []
        if token:
            out.append(token)
    return out


def stem(word):
    """A forgiving prefix for inflected and compound languages."""
    return word if len(word) <= 4 else word[:max(4, len(word) - 2)]


def matches(stemmed, word):
    """Does a text word match a stemmed query word? Compounds match on their inside too: from
    six letters, or from two Hangul syllables."""
    inside = 2 if HANGUL.match(stemmed) else 6
    return word.startswith(stemmed) or (len(stemmed) >= inside and stemmed in word)
