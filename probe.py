"""접속 테스트: GitHub 서버(해외)에서 각 사이트에 접속되는지 확인하고, 받은 HTML을 debug/ 폴더에 저장."""
import time
from pathlib import Path

import requests

URLS = {
    "school_hitech_list": "https://school.gyo6.net/hi-tech/na/ntt/selectNttList.do?mi=102319&bbsId=40752",
    "school_kgbmhs_list": "https://school.gyo6.net/kgbmhs/na/ntt/selectNttList.do?mi=121206&bbsId=38851",
    "school_hitech_main": "https://school.gyo6.net/hi-tech/main.do",
    "school_robots": "https://school.gyo6.net/robots.txt",
    "gbe_main": "https://www.gbe.kr/main/main.do",
    "gbe_robots": "https://www.gbe.kr/robots.txt",
    "dge_main": "https://www.dge.go.kr/main/main.do",
    "use_main": "https://use.go.kr/use/main.do",
    "andong_robots": "https://www.andong.go.kr/robots.txt",
    "seoul_work_list": "https://work.sen.go.kr/work/search/recInfo/BD_selectSrchRecInfo.do",
    "goe_list": "https://www.goe.go.kr/recruit/ad/func/pb/hnfpPbancList.do?mi=10502",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

out = Path("debug")
out.mkdir(exist_ok=True)
report = []
for name, url in URLS.items():
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.encoding = r.apparent_encoding if r.encoding in (None, "ISO-8859-1") else r.encoding
        (out / f"{name}.html").write_text(r.text, encoding="utf-8")
        report.append(f"OK   {r.status_code}  {len(r.text):>8}자  {name}  ->  {r.url}")
    except Exception as e:
        report.append(f"FAIL {type(e).__name__}: {str(e)[:150]}  {name}")
    time.sleep(2)

(out / "report.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
