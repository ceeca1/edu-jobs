"""고용24 API 시험 호출: 가능한 주소 후보를 호출해 보고 응답을 debug/ 에 저장 (인증키는 가려서 저장)."""
import os
import time
from pathlib import Path

import requests

KEY = os.environ.get("WORK24_API_KEY", "").strip()
if not KEY:
    raise SystemExit("WORK24_API_KEY 시크릿이 비어 있어요. Settings > Secrets 에 등록했는지 확인하세요.")

COMMON = {"authKey": KEY, "callTp": "L", "returnType": "XML", "startPage": 1, "display": 20}
CANDIDATES = {
    "w24_basic":   ("https://www.work24.go.kr/cm/openApi/call/wk/callOpenApiSvcInfo210L01.do", {}),
    "w24_school":  ("https://www.work24.go.kr/cm/openApi/call/wk/callOpenApiSvcInfo210L01.do", {"keyword": "학교"}),
    "w24_gb":      ("https://www.work24.go.kr/cm/openApi/call/wk/callOpenApiSvcInfo210L01.do", {"region": "47000", "keyword": "학교"}),
    "legacy_basic": ("https://openapi.work.go.kr/opi/opi/opia/wantedApi.do", {}),
}

out = Path("debug")
out.mkdir(exist_ok=True)
report = []
for name, (url, extra) in CANDIDATES.items():
    params = {**COMMON, **extra}
    try:
        r = requests.get(url, params=params, timeout=30)
        text = r.text.replace(KEY, "***KEY***")
        (out / f"work24_{name}.xml").write_text(text, encoding="utf-8")
        report.append(f"OK   {r.status_code}  {len(text):>8}자  {name}  {extra}")
    except Exception as e:
        report.append(f"FAIL {type(e).__name__}: {str(e).replace(KEY, '***KEY***')[:150]}  {name}")
    time.sleep(2)

(out / "work24_report.txt").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
