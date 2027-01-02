"""Download the ATS Lexicon of the Antarctic Treaty Secretariat into cache/ats/ats.json.

Uses the documented TemaTres web service, in batches of 100 term numbers, about 135 requests and three minutes.
"""
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "cache" / "ats" / "ats.json"
SERVICE = "https://vocabularyserver.com/ats/lexicon/{}/services.php?task={}&arg={}"
LAST = 3300  # above the highest term number, 3208 on 2027-01-02
ALIGNED = 3164  # up to here the four languages share their numbers; later terms need the declared links


def ask(language, task, argument):
    time.sleep(0.5)
    request = urllib.request.Request(SERVICE.format(language, task, argument), headers={"User-Agent": "curl/8.7.1"})
    page = urllib.request.urlopen(request, timeout=60).read().decode("utf-8")
    for block in re.findall(r"<term>(.*?)</term>", page, re.S):
        fields = dict(re.findall(r"<(\w+)>\s*<!\[CDATA\[(.*?)\]\]>", block, re.S))
        if "term_id" in fields:
            yield fields


def language_terms(language):
    return {f["term_id"]: f["string"].strip() for start in range(1, LAST, 100)
            for f in ask(language, "fetchTerms", ",".join(map(str, range(start, start + 100))))}


def main():
    languages = ("en", "es", "fr", "ru")
    with ThreadPoolExecutor(2) as pool:
        terms = dict(zip(languages, pool.map(language_terms, languages)))
    links = {key: {f["url"].split("/lexicon/")[1][:2]: (f["term_id"], f["string"].strip())
                   for f in ask("en", "fetchTargetTerms", key)} for key in terms["en"] if int(key) > ALIGNED}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"terms": terms, "links": links}, ensure_ascii=False), encoding="utf-8")
    print({language: len(names) for language, names in terms.items()}, len(links), "linked one by one")


if __name__ == "__main__":
    main()
