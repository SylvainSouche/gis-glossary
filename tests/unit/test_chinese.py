"""python3 tests/unit/test_chinese.py - Simplified or Traditional, as told by tools/chinese.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from chinese import chinese_code  # noqa: E402

CODES = [("解析度", "zh-Hans"), ("遙測", "zh-Hant"), ("遥感", "zh-Hans"), ("黑海地區", "zh-Hant"), ("魟属", "zh-Hans"),
         ("苯噁威", "zh-Hans")]
errors = [f"wrong code: {t}" for t, code in CODES if chinese_code(t) != code]
print("\n".join(errors) or f"ok: {len(CODES)} cases")
sys.exit(1 if errors else 0)
