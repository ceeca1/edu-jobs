"""접속 테스트 2차: 경북·대구·울산 게시판과 고용24 채용검색 화면을 받아 debug/ 에 저장."""
import time
from pathlib import Path

import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

# (이름, 주소, 먼저 들러야 하는 주소)
URLS = [
    ("gbe_recruit", "https://www.gbe.kr/main/na/ntt/selectNttList.do?mi=3626&bbsId=1887", None),
    ("gbe_edu_staff", "https://www.gbe.kr/main/na/ntt/selectNttList.do?mi=3636&bbsId=1890", None),
    ("gbe_exam", "https://www.gbe.kr/main/na/ntt/selectNttList.do?mi=3538&bbsId=1882", None),
    ("gbe_job_main", "https://www.gbe.kr/job/main.do", None),
    ("gbe_andong_main", "https://www.gbe.kr/ad/main.do", None),
    ("dge_main", "https://www.dge.go.kr/main/main.do", "https://www.dge.go.kr/sso/index.jsp"),
    ("use_main_www", "https://www.use.go.kr/use/main.do", None),
    ("use_main_http", "http://use.go.kr/", None),
    ("use_robots", "https://www.use.go.kr/robots.txt", None),
    ("work24_search", "https://www.work24.go.kr/wk/a/b/1200/retriveDtlEmpSrchList.do?keyword=%ED%95%99%EA%B5%90&region=47000", None),
]

out = Path("debug")
out.mkdir(exist_ok=True)
report = []
for name, url, warmup in URLS:
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        if warmup:
            s.get(warmup, timeout=30)
        r = s.get(url, timeout=30)
        r.encoding = r.apparent_encoding if r.encoding in (None, "ISO-8859-1") else r.encoding
        (out / f"p2_{name}.html").write_text(r.text, encoding="utf-8")
        report.append(f"OK   {r.status_code}  {len(r.text):>8}자  {name}  ->  {r.url}")
    except Exception as e:
        report.append(f"FAIL {type(e).__name__}: {str(e)[:150]}  {name}")
    time.sleep(2)

(out / "report2.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
