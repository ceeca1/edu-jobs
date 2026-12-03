"""필터링 · 직종 태그 · 지역 추출."""
import re

# 기관명/제목에서 시도를 찾기 위한 표기 (긴 표기를 먼저 검사)
REGIONS = [
    ("서울", ["서울특별시", "서울"]),
    ("부산", ["부산광역시", "부산"]),
    ("대구", ["대구광역시", "대구"]),
    ("인천", ["인천광역시", "인천"]),
    ("광주", ["광주광역시"]),
    ("대전", ["대전광역시", "대전"]),
    ("울산", ["울산광역시", "울산"]),
    ("세종", ["세종특별자치시", "세종"]),
    ("경기", ["경기도", "경기"]),
    ("강원", ["강원특별자치도", "강원도", "강원"]),
    ("충북", ["충청북도", "충북"]),
    ("충남", ["충청남도", "충남"]),
    ("전북", ["전북특별자치도", "전라북도", "전북"]),
    ("전남", ["전라남도", "전남"]),
    ("경북", ["경상북도", "경북"]),
    ("경남", ["경상남도", "경남"]),
    ("제주", ["제주특별자치도", "제주"]),
]


def _compact(text):
    return re.sub(r"\s+", "", text or "")


def detect_region(org, title):
    # 기관명을 먼저 보고, 없으면 제목에서 찾음
    for text in (org, title):
        t = _compact(text)
        for region, words in REGIONS:
            if any(w in t for w in words):
                return region
    return "기타"


def classify(item, cfg):
    """관련 공고면 태그를 붙여 돌려주고, 아니면 None."""
    title, org = item.get("title", ""), item.get("org", "")
    t_title = _compact(title)
    both = _compact(org + " " + title)

    if any(_compact(x) in t_title for x in cfg["exclude"]):
        return None
    if not any(_compact(m) in both for m in cfg["edu_markers"]):
        return None

    tag = None
    for name, words in cfg["tags"].items():
        if any(_compact(w) in t_title for w in words):
            tag = name
            break
    if tag is None:
        return None

    item["tag"] = tag
    item["region"] = detect_region(org, title)
    return item
