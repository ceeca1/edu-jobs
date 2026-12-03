"""매일 실행되는 본체: 수집 → 필터/태그 → 누적 저장 → 웹페이지용 데이터 생성."""
import json
import logging
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from core.classify import classify
from scrapers import gbe, korea_kr, work24

ROOT = Path(__file__).parent
DB_PATH = ROOT / "data" / "jobs.json"
SITE_DATA = ROOT / "site" / "data.json"
SITE_STATUS = ROOT / "site" / "status.json"
KST = ZoneInfo("Asia/Seoul")

SCRAPERS = {
    "korea_kr": korea_kr,
    "gbe": gbe,
    "work24": work24,
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("main")


def norm_key(item):
    """출처가 달라도 같은 공고인지 비교하기 위한 키."""
    text = (item.get("org", "") + item.get("title", "")).lower()
    text = re.sub(r"\(?재공고\)?|\d+차", "", text)
    return re.sub(r"[^0-9a-z가-힣]", "", text)


def load_db():
    if DB_PATH.exists():
        return json.loads(DB_PATH.read_text(encoding="utf-8"))
    return {"jobs": {}}


def run_source(name, module, db, cfg):
    """테스트용: FIXTURE_DIR 환경변수가 있으면 인터넷 대신 그 폴더의 <소스이름>.html 을 읽음."""
    fixture_dir = os.environ.get("FIXTURE_DIR")
    if fixture_dir:
        path = Path(fixture_dir) / f"{name}.html"
        if not path.exists():
            return [], ["테스트 파일 없음"]
        return module.parse_list(path.read_text(encoding="utf-8")), ["테스트 데이터"]
    known = {j["source_id"] for j in db["jobs"].values() if j["source"] == name}
    normal, first = cfg["pages"].get(name, [5, 5])
    return module.fetch(known, max_pages=normal if known else first, delay=cfg["request_delay_sec"])


def main():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    now = datetime.now(KST)
    today = now.date().isoformat()
    db = load_db()
    jobs = db["jobs"]

    # 설정(키워드)이 바뀌었을 수 있으니 기존 공고도 다시 분류
    for key in list(jobs):
        if classify(jobs[key], cfg) is None:
            del jobs[key]

    # 이미 저장된 재공고 중복 정리: 같은 공고면 가장 최근 게시본만 남김
    latest = {}
    for key, j in sorted(jobs.items(), key=lambda kv: kv[1].get("posted") or ""):
        nk = norm_key(j)
        if nk in latest:
            del jobs[latest[nk]]
        latest[nk] = key

    statuses, failed = [], 0
    for name, module in SCRAPERS.items():
        if not cfg["sources"].get(name):
            continue
        st = {"name": module.SOURCE_NAME, "ok": True, "fetched": 0, "matched": 0, "new": 0, "notes": []}
        try:
            raw, notes = run_source(name, module, db, cfg)
            st["fetched"], st["notes"] = len(raw), notes
        except Exception as e:  # 한 소스가 죽어도 나머지는 계속
            log.exception("%s 수집 실패", name)
            st.update(ok=False, error=f"{type(e).__name__}: {e}"[:300])
            statuses.append(st)
            failed += 1
            continue

        existing_norm = {norm_key(j): k for k, j in jobs.items()}
        for item in raw:
            if classify(item, cfg) is None:
                continue
            st["matched"] += 1
            key = f"{item['source']}:{item['source_id']}"
            if key in jobs:
                item["first_seen"] = jobs[key]["first_seen"]
                jobs[key].update(item)
                continue
            other = existing_norm.get(norm_key(item))
            if other and other in jobs:
                if jobs[other]["source"] != item["source"]:
                    continue  # 다른 사이트에 이미 있는 같은 공고
                if (item.get("posted") or "") <= (jobs[other].get("posted") or ""):
                    continue  # 더 오래된 게시본
                del jobs[other]  # 재공고: 예전 것을 지우고 새 공고로 교체
            item["first_seen"] = today
            jobs[key] = item
            existing_norm[norm_key(item)] = key
            st["new"] += 1
        statuses.append(st)

    # 마감 처리 · 오래된 공고 정리
    cutoff_closed = (now.date() - timedelta(days=cfg["keep_closed_days"])).isoformat()
    cutoff_nodate = (now.date() - timedelta(days=45)).isoformat()
    for key in list(jobs):
        j = jobs[key]
        j["closed"] = bool(j.get("deadline") and j["deadline"] < today)
        if j["closed"] and j["deadline"] < cutoff_closed:
            del jobs[key]
        elif not j.get("deadline") and j["first_seen"] < cutoff_nodate:
            del jobs[key]

    DB_PATH.parent.mkdir(exist_ok=True)
    DB_PATH.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")

    public = sorted(jobs.values(), key=lambda j: (j.get("deadline") or "9999", j["title"]))
    SITE_DATA.write_text(json.dumps({"today": today, "jobs": public}, ensure_ascii=False), encoding="utf-8")
    SITE_STATUS.write_text(json.dumps({
        "updated_at": now.strftime("%Y-%m-%d %H:%M"),
        "sources": statuses,
        "active": sum(1 for j in public if not j["closed"]),
        "new_today": sum(1 for j in public if j["first_seen"] == today),
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    log.info("완료: 진행중 %d건, 오늘 신규 %d건",
             sum(1 for j in public if not j["closed"]),
             sum(1 for j in public if j["first_seen"] == today))
    for st in statuses:
        if not st["ok"]:
            print(f"::warning::{st['name']} 수집 실패 — {st.get('error')}")
        for n in st["notes"]:
            print(f"::notice::{st['name']}: {n}")

    if statuses and failed == len(statuses):
        sys.exit(1)  # 전부 실패하면 GitHub가 실패 메일을 보내줌


if __name__ == "__main__":
    main()
