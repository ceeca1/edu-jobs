"""정책브리핑(korea.kr) 채용정보 수집기.

정책브리핑 채용정보는 인사혁신처 나라일터 공고를 그대로 보여주는 곳으로,
교육청·교육지원청·각 학교 공고가 전국 단위로 올라옵니다.
목록은 표 형식(공고명 | 기관명 | 게시일 | 공고 마감일), 한 페이지 20건, 최신순입니다.
"""
import re
import time
import logging

import requests
from bs4 import BeautifulSoup

SOURCE = "korea_kr"
SOURCE_NAME = "나라일터(정책브리핑)"
BASE = "https://www.korea.kr"
LIST_URL = BASE + "/archive/recruitInfoList.do"
VIEW_RE = re.compile(r"recruitInfoView\.do\?dataId=(\d+)")
DATE_RE = re.compile(r"(\d{4})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 edu-job-tracker/1.0"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
}

log = logging.getLogger(SOURCE)


def _norm_date(text):
    m = DATE_RE.search(text or "")
    if not m:
        return None
    y, mo, d = m.groups()
    return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"


def parse_list(html):
    """목록 HTML에서 공고 리스트를 뽑아냅니다. 표/리스트 구조가 조금 바뀌어도 버티도록 작성."""
    soup = BeautifulSoup(html, "html.parser")
    items, seen = [], set()

    for a in soup.find_all("a", href=VIEW_RE):
        data_id = VIEW_RE.search(a["href"]).group(1)
        if data_id in seen:
            continue
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        seen.add(data_id)

        row = a.find_parent("tr") or a.find_parent("li")
        org, dates = "", []
        if row is not None:
            cells = row.find_all(["td", "th"]) if row.name == "tr" else row.find_all(["span", "em", "p", "div"])
            for c in cells:
                t = c.get_text(" ", strip=True)
                if not t or title in t:
                    continue
                d = _norm_date(t)
                if d and len(t) <= 14:
                    dates.append(d)
                elif not org:
                    org = t
            if not dates:  # 셀 구분이 없으면 행 전체 텍스트에서 날짜 추출
                row_text = row.get_text(" ", strip=True)
                dates = [_norm_date(m.group(0)) for m in DATE_RE.finditer(row_text)]

        items.append({
            "source": SOURCE,
            "source_name": SOURCE_NAME,
            "source_id": data_id,
            "title": title,
            "org": org,
            "posted": dates[0] if len(dates) >= 1 else None,
            "deadline": dates[1] if len(dates) >= 2 else None,
            "url": f"{BASE}/archive/recruitInfoView.do?dataId={data_id}",
        })
    return items


def fetch(known_ids, max_pages=15, delay=2.0, session=None):
    """최신 페이지부터 읽다가, 한 페이지가 전부 이미 본 공고면 멈춥니다.

    반환: (공고 리스트, 메모 리스트)
    """
    s = session or requests.Session()
    s.headers.update(HEADERS)
    results, notes = [], []
    prev_ids = None

    for page in range(1, max_pages + 1):
        resp = s.get(LIST_URL, params={"pageIndex": page}, timeout=30)
        resp.raise_for_status()
        items = parse_list(resp.text)

        if page == 1 and not items:
            raise RuntimeError("1페이지에서 공고를 하나도 못 찾음 — 사이트 구조가 바뀌었거나 접속이 차단됐을 수 있음")
        if not items:
            break

        ids = [it["source_id"] for it in items]
        if prev_ids is not None and ids == prev_ids:
            notes.append("페이지 넘김이 동작하지 않아 1페이지(최신 20건)만 수집됨")
            break
        prev_ids = ids

        results.extend(items)
        if all(i in known_ids for i in ids):
            break
        time.sleep(delay)

    log.info("수집 %d건 (%d페이지)", len(results), page)
    return results, notes
