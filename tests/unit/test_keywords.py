"""python3 tests/unit/test_keywords.py - matching rules of tools/keywords.py, script by script."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from chinese import chinese_code  # noqa: E402
from keywords import index_words, matches, stem, words  # noqa: E402


def finds(term, text):
    vocabulary = index_words(words(text))
    return all(any(matches(stem(w), v) for v in vocabulary) for w in index_words(words(term), query=True))


FOUND = [
    ("土地利用", "東京都の土地利用図"), ("川", "石狩川"), ("土地覆蓋", "全国土地覆盖数据"), ("遥感", "衛星遙感影像"),
    ("土地覆盖", "全国土地覆盖数据"),
    ("ダム", "ダムの位置"), ("토지이용", "서울시 토지이용도"), ("지도", "수치지도를 제공"),
    ("IRMAK", "Kızılırmak ırmağı, ırmak ağı"), ("İL SINIRI", "il sınırı"), ("ılıman", "ILIMAN iklim"),
    ("خريطة", "الخريطة الطبوغرافية"), ("أراضي", "استخدام الاراضي"), ("مِياه", "المياه الجوفية"),
    ("землепользование", "карта землепользования"), ("cartografía", "CARTOGRAFIA base"),
]
NOT_FOUND = [("土地利用", "利用者の土地"), ("ガス", "カスケード"), ("지도", "지리 정보"), ("地図", "土地"), ("解析度", "分辨率")]
CODES = [("解析度", "zh-Hans"), ("遙測", "zh-Hant"), ("遥感", "zh-Hans"), ("黑海地區", "zh-Hant"), ("魟属", "zh-Hans"),
         ("苯噁威", "zh-Hans")]
errors = [f"should match: {p}" for p in FOUND if not finds(*p)] + [f"should not match: {p}" for p in NOT_FOUND if finds(*p)] + [
    f"wrong code: {t}" for t, code in CODES if chinese_code(t) != code]
print("\n".join(errors) or f"ok: {len(FOUND) + len(NOT_FOUND) + len(CODES)} cases")
sys.exit(1 if errors else 0)
