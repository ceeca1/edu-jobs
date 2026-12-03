"""고용24 채용정보 검색 화면 수집기 (경북·대구·울산).

학교가 고용센터를 통해 올리는 구인공고를 지역 + 사업장명 키워드로 찾습니다.
고용24 robots.txt 는 채용검색 화면(/wk/)을 막지 않습니다.
"""
import re
import time
import logging

import requests
from bs4 import BeautifulSoup

SOURCE = "work24"
SOURCE_NAME = "고용24"
BASE = "https://www.work24.go.kr"
LIST_URL = BASE + "/wk/a/b/1200/retriveDtlEmpSrchList.do"
REGIONS = {"47000": "경북", "27000": "대구", "31000": "울산"}
KEYWORDS = ["학교", "교육청", "교육지원청"]
AUTH_RE = re.compile(r"wantedAuthNo=([A-Za-z0-9]+)")
CLOSE_RE = re.compile(r"마감일\s*:\s*(\d{4}-\d{2}-\d{2})")
REG_RE = re.compile(r"등록일\s*:\s*(\d{4}-\d{2}-\d{2})")
LOC_RE = re.compile(r"((?:경상북도|대구광역시|울산광역시)\s[^|]{1,30})")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 edu-job-tracker/1.0",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

log = logging.getLogger(SOURCE)


def parse_list(html, region_name=""):
    soup = BeautifulSoup(html, "html.parser")
    items = []
    for tr in soup.find_all("tr", id=re.compile(r"^list\d+")):
        link = tr.find("a", href=AUTH_RE)
        if link is None:
            continue
        comp = tr.find("a", class_="cp_name")
        company = comp.get_text(" ", strip=True) if comp else ""
        text = tr.get_text(" | ", strip=True)
        loc = LOC_RE.search(text)
        close = CLOSE_RE.search(text)
        reg = REG_RE.search(text)
        items.append({
            "source": SOURCE,
            "source_name": SOURCE_NAME,
            "source_id": AUTH_RE.search(link["href"]).group(1),
            "title": link.get_text(" ", strip=True),
            "org": f"{company} ({loc.group(1).strip()})" if loc else f"{company} ({region_name})",
            "posted": reg.group(1) if reg else None,
            "deadline": close.group(1) if close else None,  # '채용시까지'면 None
            "url": BASE + link["href"],
            "org_rule": "school",                 # 사업장명이 학교·교육청인지로 판별
            "default_tag": "기타 교육공무직",
        })
    return items


def fetch(known_ids, max_pages=2, delay=2.0, session=None):
    s = session or requests.Session()
    s.headers.update(HEADERS)
    results, notes, seen = [], [], set()
    keyword_hits = 0
    for code, rname in REGIONS.items():
        for kw in KEYWORDS:
            for page in range(1, max_pages + 1):
                params = {
                    "region": code, "keyword": kw, "keywordBusiNm": "Y", "keywordWantedTitle": "Y",
                    "resultCnt": 50, "sortField": "DATE", "sortOrderBy": "DESC",
                    "pageIndex": page, "currentPageNo": page, "siteClcd": "all",
                }
                resp = s.get(LIST_URL, params=params, timeout=40)
                resp.raise_for_status()
                items = parse_list(resp.text, rname)
                if not items:
                    break
                new_here = 0
                for it in items:
                    if kw in it["org"] or kw in it["title"]:
                        keyword_hits += 1
                    if it["source_id"] not in seen:
                        seen.add(it["source_id"])
                        results.append(it)
                        new_here += it["source_id"] not in known_ids
                time.sleep(delay)
                if new_here == 0:
                    break
    if results and keyword_hits < len(results) * 0.2:
        notes.append("키워드 검색이 적용되지 않은 것 같음 — 지역 최신 공고 중 학교만 골라냄")
    log.info("수집 %d건", len(results))
    return results, notes
