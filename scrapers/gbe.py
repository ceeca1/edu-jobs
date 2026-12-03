"""경상북도교육청(gbe.kr) 구인 게시판 수집기.

경북 학교·직속기관·교육지원청이 직접 올리는 공고가 모이는 게시판:
- 교육공무직원 구인 (mi=3636, bbsId=1890): 조리실무사, 영양사, 사무직원 대체 등
- 구인(교원 중심) (mi=3626, bbsId=1887): 대부분 교원이지만 실무사 공고가 섞임
표 열: 번호 | 제목 | 지역 | 급별/기관별 | 작성자 | 등록일 | 마감일자 | 첨부
"""
import re
import time
import logging

import requests
from bs4 import BeautifulSoup

SOURCE = "gbe"
SOURCE_NAME = "경북교육청 구인게시판"
BASE = "https://www.gbe.kr"
LIST_URL = BASE + "/main/na/ntt/selectNttList.do"
BOARDS = [
    {"mi": "3636", "bbsId": "1890", "default_tag": "기타 교육공무직"},  # 교육공무직원 게시판: 모두 관련 공고
    {"mi": "3626", "bbsId": "1887", "default_tag": None},              # 교원 위주: 태그가 맞는 것만
]
DATE_RE = re.compile(r"(\d{4})\s*[./\-]\s*(\d{1,2})\s*[./\-]\s*(\d{1,2})")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 edu-job-tracker/1.0",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
PAGING_FIELDS = {
    "listUseAt": "Y", "replyAt": "N", "cvplAt": "N", "nttCnChk": "N", "sysId": "main",
    "bbsTy": "NORMAL", "resveInsertAt": "N", "newHour": "24", "noticeAt": "Y",
    "sysIdChk": "N", "answerTy": "Y", "useAt": "Y",
}

log = logging.getLogger(SOURCE)


def _date(text):
    m = DATE_RE.search(text or "")
    return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None


def parse_list(html, board=None):
    board = board or BOARDS[0]
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if table is None:
        return []
    items = []
    for tr in table.find_all("tr"):
        a = tr.find("a", attrs={"data-id": True})
        tds = tr.find_all("td")
        if a is None or len(tds) < 7:
            continue
        cells = [td.get_text(" ", strip=True) for td in tds]
        ntt = a["data-id"]
        area, writer = cells[2], cells[4]
        items.append({
            "source": SOURCE,
            "source_name": SOURCE_NAME,
            "source_id": f"{board['bbsId']}-{ntt}",
            "title": a.get_text(" ", strip=True),
            "org": f"경상북도교육청 · {area} · {writer}",
            "posted": _date(cells[5]),
            "deadline": _date(cells[6]),
            "url": f"{BASE}/main/na/ntt/selectNttInfo.do?mi={board['mi']}&bbsId={board['bbsId']}&nttSn={ntt}",
            "default_tag": board["default_tag"],
        })
    return items


def fetch(known_ids, max_pages=5, delay=2.0, session=None):
    s = session or requests.Session()
    s.headers.update(HEADERS)
    results, notes = [], []
    for board in BOARDS:
        prev = None
        for page in range(1, max_pages + 1):
            if page == 1:
                resp = s.get(LIST_URL, params={"mi": board["mi"], "bbsId": board["bbsId"]}, timeout=30)
            else:
                data = {**PAGING_FIELDS, "currPage": page, "mi": board["mi"], "bbsId": board["bbsId"]}
                resp = s.post(LIST_URL, data=data, timeout=30)
            resp.raise_for_status()
            items = parse_list(resp.text, board)
            if page == 1 and not items:
                raise RuntimeError(f"게시판 {board['bbsId']} 1페이지에서 공고를 못 찾음 — 구조 변경 또는 차단 의심")
            ids = [i["source_id"] for i in items]
            if not items or ids == prev:
                if ids == prev:
                    notes.append(f"게시판 {board['bbsId']}: 페이지 넘김이 동작하지 않아 1페이지만 수집")
                break
            prev = ids
            results.extend(items)
            if all(i in known_ids for i in ids):
                break
            time.sleep(delay)
        time.sleep(delay)
    log.info("수집 %d건", len(results))
    return results, notes
