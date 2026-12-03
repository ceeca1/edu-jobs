# 🏫 교육공무직 공고 모음

전국 학교·교육청의 교육공무직(교무실무사, 취업지원관 등)과 계약직 공고를
**매일 아침 7시쯤 자동으로 모아서** 웹페이지로 보여줍니다.

- 지인 공유 링크: `https://<내 GitHub 아이디>.github.io/<저장소 이름>/`
- 지역·직종을 미리 골라 둔 링크도 만들 수 있어요: `.../?region=경북&tag=교무실무사`

## 처음 설정 (한 번만)

1. GitHub에서 **New repository** → 이름 예: `edu-jobs` → **Public** 선택 → Create
2. 저장소 화면에서 **Add file → Upload files** → 이 폴더 안의 파일과 폴더를 전부 끌어다 놓고 → Commit
   - `.github` 폴더는 숨김 폴더라 안 보일 수 있어요. 안 올라갔으면 아래 "자주 막히는 곳"을 보세요
3. **Settings → Pages** → Source를 **GitHub Actions**로 변경
4. **Settings → Actions → General** → 맨 아래 Workflow permissions를 **Read and write permissions**로 변경 → Save
5. **Actions 탭** → 왼쪽 "매일 공고 수집" → **Run workflow** 버튼 → 초록 체크가 뜨면 성공
6. Settings → Pages 맨 위에 뜨는 주소가 공유 링크예요

## 고치고 싶을 때

| 하고 싶은 것 | 고칠 파일 |
|---|---|
| 직종 키워드 추가/제외 | `config.yaml`의 `tags`, `exclude` |
| 실행 시간 변경 | `.github/workflows/daily.yml`의 `cron` (UTC 기준, 한국시간 −9시간) |
| 화면 디자인 | `site/index.html` |

## 자주 막히는 곳

- **`.github` 폴더가 안 올라감**: 저장소에서 Add file → Create new file → 파일 이름에
  `.github/workflows/daily.yml` 을 그대로 입력하고 내용을 붙여넣기
- **Actions가 빨간 X로 실패**: 실패한 실행을 눌러 "공고 수집" 단계 로그 확인
  - `403`, `Connection`, `Timeout` 오류 → 사이트가 해외(GitHub 서버) 접속을 막는 경우.
    집이나 사무실 PC를 실행기로 연결하는 방법(self-hosted runner)으로 바꾸면 해결돼요
  - `1페이지에서 공고를 하나도 못 찾음` → 사이트 구조가 바뀐 경우. 수집기 수정 필요
- **페이지 상단에 "페이지 넘김이 동작하지 않아…" 표시**: 하루 최신 20건만 수집되는 상태라 수정이 필요해요

## 테스트 (내 PC에서)

```bash
pip install -r requirements.txt
FIXTURE_HTML=tests/fixture_korea_kr.html python main.py   # 인터넷 없이 테스트 데이터로 실행
python main.py                                            # 실제 수집
```
테스트 후에는 `data/jobs.json`을 지우고 올려주세요 (가짜 공고가 섞이지 않게).
