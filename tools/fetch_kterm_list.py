#!/usr/bin/env python3
"""
fetch_kterm_list.py - list the terms of one K-term glossary that carry the KOGL Type 1 mark.

K-term (https://kli.korean.go.kr/term/) republishes Korean agency glossaries and marks the licence of
each entry. Its result lists give id, Korean term and original writing, not the translation.
Usage: fetch_kterm_list.py "공간 정보 용어 사전" OUTPUT.csv   (one request per 100 terms, 0.6 MB each)
"""

import csv
import html
import re
import sys
import time
import urllib.parse
import urllib.request

ADDRESS = "https://kli.korean.go.kr/term/search/indexSearchList.do?lang=en"
ITEM = re.compile(r'name="listTrgtWordNo" value="(\d+)".*?<strong class="kor">(.*?)</strong>'
                  r'(?:\s*<span class="foreign[^"]*">(.*?)</span>)?', re.S)


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()


def main():
    glossary, output = sys.argv[1:3]
    rows, page = [], 1
    while True:
        query = urllib.parse.urlencode({
            "listType": "search", "detailYn": "Y", "sort": "ka", "pageIndex": page, "pageUnit": 100,
            "origin": glossary, "originTy": "gls", "wordTy": "all", "nkWordTy": "all", "trgtWordTy": "all",
            "imprmnRt": "all", "krGvrnLcnsTy": "1", "searchWord": ""})
        with urllib.request.urlopen(ADDRESS, query.encode(), timeout=120) as answer:
            text = answer.read().decode("utf8")
        total = int(re.search(r'id="resultTotalCount" value="(\d+)"', text)[1])
        items = [(i, clean(korean), clean(origin)) for i, korean, origin in ITEM.findall(text)]
        rows += items
        if not items or len(rows) >= total:
            break
        page += 1
        time.sleep(1)
    if len({row[0] for row in rows}) != total:
        sys.exit(f"expected {total} terms, got {len(rows)}")
    with open(output, "w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("id", "korean", "origin"), *rows])
    print(total, "terms")


if __name__ == "__main__":
    main()
