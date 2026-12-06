# AI 학습 레이더

최근 AI 소식을 **어디서, 어떻게 따라가고, 직접 무엇을 해봤는지** 한 화면에 남기는 개인 도구예요.

1. **수집**: 공식 RSS/Atom 피드(OpenAI, Google AI, Hugging Face, Simon Willison, GeekNews, arXiv)에서 새 글을 모아요.
2. **분류**: 제목·요약의 단어로 주제를 붙여요 (모델 출시, 에이전트·개발 도구, 기업 도입·AX, RAG·평가, 프롬프트, 정책·안전, 연구).
3. **주간 요약**: Claude Code에서 `/ai-weekly` 를 실행하면 이번 주 핵심, 기업 고객에게 주는 의미, 해볼 실험 1개를 `digests/` 에 정리해요.
4. **실험 준비**: `/ai-try` 로 실험 폴더(`experiments/`)에 비교 프롬프트 A/B, 가상 입력, 평가 기준표, 자동 검사 스크립트를 만들어요. 실행과 판단은 내가 해요.
5. **실험 기록**: 직접 해본 것을 `/ai-log` 로 `learning_log.csv` 에 남겨요. 잘 안 된 결과도 그대로 적어요.
6. **대시보드**: `dashboard.html` 에서 소식, 실험 기록, 주간 요약, 주별 학습량을 봐요.

API 키가 필요 없고, Python 3.11 이상만 있으면 돼요 (외부 패키지 없음).

## 사용법

```bash
uv run ai_radar.py                  # 피드 수집 + 대시보드 갱신 (처음 실행 시 .venv 자동 생성)
uv run ai_radar.py --dashboard-only # 수집 없이 대시보드만
uv run tests/test_ai_radar.py       # 가짜 피드로 시험 (네트워크 안 씀)
```

uv가 `pyproject.toml` 과 `.python-version`(3.12)을 보고 이 폴더 전용 `.venv` 를 알아서 만들어요. 외부 패키지는 없어요.

Windows는 `run.bat`, Mac/Linux는 `run.sh` 를 더블클릭하거나 실행해도 돼요.

Claude Code (이 폴더에서 `claude` 실행):

```
/ai-weekly
/ai-try                                  # 최신 주간 요약의 "이번 주 해볼 실험"으로 준비
/ai-try 회의록 요약 프롬프트: 액션 아이템 형식 지정 여부 비교
/ai-log experiments/YYYY-MM-DD-이름          # 실험 폴더의 results.md 로 기록
/ai-log GPT 새 모델로 회의록 요약 프롬프트를 비교해 봄. 기존보다 액션아이템 누락이 적었음. 30분
```

`/ai-try` 는 준비만 해요. AI를 대신 호출하거나 결과·점수를 채우지 않아요. 프롬프트를 직접 실행해서 결과를 `outputs/` 에 넣고, `uv run experiments/폴더이름/check.py` 로 형식·누락·숫자를 검사한 뒤 `results.md` 를 직접 채우세요. `results.md` 가 비어 있으면 `/ai-log` 는 기록하지 않아요.

## Python 연결

`run.bat` 은 아래 순서로 Python을 찾고, 어떤 Python을 썼는지 화면에 보여줘요.

0. uv (`uv run`, 추천)
1. 지금 활성화된 venv (`VIRTUAL_ENV`)
2. 이 폴더 안의 `.venv`
3. `RADAR_PYTHON` 환경 변수에 적은 경로
4. `py`, `python`

작업 스케줄러처럼 venv를 활성화할 수 없는 곳에서 돌릴 때는 3번을 쓰세요.

```
setx RADAR_PYTHON "C:\경로\내venv\Scripts\python.exe"
```

## 자동 수집과 휴대폰에서 보기

GitHub Actions가 매일 **한국 시간 07:07** 에 피드를 모으고, 대시보드를 GitHub Pages에 올려요. 휴대폰 브라우저에서 `https://<내 GitHub 아이디>.github.io/ai-learning-radar/` 로 볼 수 있어요.

워크플로(`.github/workflows/radar.yml`)가 도는 때:

- 매일 07:07 (cron `7 22 * * *`, UTC 기준)
- Actions 탭에서 수동 실행 (Run workflow)
- main 브랜치에 `digests/`, `learning_log.csv`, `config.toml`, `dashboard_template.html`, `ai_radar.py` 가 push될 때. `/ai-weekly`, `/ai-log` 결과를 push하면 몇 분 뒤 휴대폰 화면에도 반영돼요.

하는 일: 수집 → `data/` 가 바뀌었으면 `radar-bot` 이름으로 커밋·push → `dashboard.html` 을 Pages에 배포.

### 설정 순서 (처음 한 번)

1. GitHub에 `ai-learning-radar` 저장소를 **public** 으로 만들고 main 브랜치로 push해요.
2. 저장소 **Settings → Pages → Build and deployment → Source** 를 **GitHub Actions** 로 바꿔요.
3. **Settings → Actions → General → Workflow permissions** 를 **Read and write permissions** 로 바꾸고 저장해요.
4. **Actions** 탭 → "AI 학습 레이더" → **Run workflow** 로 한 번 실행해요. 성공하면 실행 화면의 deploy 단계에 Pages 주소가 나와요.

### 주의할 점

- **공개 범위**: 무료 계정에서 Pages를 쓰려면 저장소가 public이어야 해요. 그러면 `learning_log.csv`, `digests/`, `experiments/`, `data/` 와 대시보드가 **누구에게나 보여요.** 고객사 이름, 내부 숫자, 개인정보는 적지 마세요.
- **API 키·토큰을 파일에 넣지 마세요.** 워크플로는 GitHub가 자동으로 주는 `GITHUB_TOKEN` 만 써요.
- **로컬과 봇이 같은 `data/` 를 고쳐요.** 봇이 매일 `data/` 를 커밋하니까 로컬에서 작업하기 전에 `git pull` 부터 하세요. 로컬에서 `uv run ai_radar.py`(또는 `/ai-weekly`)로 수집해서 `data/` 가 바뀌었다면, push하기 전에 `git restore data/` 로 되돌리세요. 수집은 Actions가 하니까 버려도 괜찮아요.
- **공개·비공개 기록**: PC에서 대시보드를 만들면 `learning_log_private.csv` 의 사유별 개수만 `data/private_summary.json` 에 적혀요. 공개 페이지는 이 개수와 사유만 보여주고, 원문은 PC의 대시보드에서만 "비공개" 표시와 함께 보여요. 비공개 기록을 추가하면 `uv run ai_radar.py --dashboard-only` 를 실행한 뒤 `data/private_summary.json` 을 커밋·push하세요.
- `dashboard.html` 은 `.gitignore` 에 들어 있어요. 로컬에서는 지금처럼 만들어 보고, 공개 화면은 Actions가 만들어요.
- 예약 실행은 GitHub 사정으로 몇 분에서 수십 분 늦을 수 있어요. 저장소에 60일 동안 활동이 없으면 예약 실행이 멈추니, 그럴 땐 Actions 탭에서 다시 켜세요.
- 실패한 피드는 지금처럼 대시보드 하단에 나와요. 실행 자체가 실패하면 Actions 탭에서 빨간 X가 붙은 실행을 열어 로그를 보세요.

## 추천 루틴 (주 1회 60~90분)

| 언제 | 무엇을 | 남는 것 |
|---|---|---|
| 월요일 아침 10분 | `/ai-weekly` | 주간 요약 1개 |
| 월요일 5분 | `/ai-try` | 실험 폴더 (프롬프트 A/B, 입력, 기준표) |
| 주중 30~60분 | 직접 실행 → `outputs/` 에 결과 저장 → `check.py` → `results.md` 작성 | 직접 써본 경험 |
| 실험 직후 5분 | `/ai-log experiments/폴더이름` | 실험 기록 1줄 |

흐름: `/ai-weekly` → `/ai-try` → 직접 실행 → `/ai-log`

## 설정 (`config.toml`)

- `[[feeds]]`: 피드 추가·삭제. 일반 기술 뉴스처럼 AI 외 글이 섞인 피드는 `filter = true`.
- `[filter] keywords`: 필터 피드에 적용할 AI 키워드. 짧은 영어 단어(AI, RAG)는 단어 단위로 비교해서 오탐을 줄여요.
- `[topics]`: 주제 이름과 단어 목록.
- 실패한 피드는 수집 로그와 대시보드 하단에 이름과 이유가 나와요.

## 지키는 원칙

- **공식 피드만** 읽어요. 로그인이 필요한 사이트나 화면 크롤링은 하지 않아요.
- 글 본문은 저장하지 않아요. **제목, 링크, 300자 이내 요약**만 저장하고, 자세한 내용은 원문 링크로 봐요.
- 주간 요약은 원문을 길게 옮기지 않고 내 말로 정리해요.
- 실험 기록에는 **실제로 해본 것과 실제 결과만** 적어요.
- 실험 기록은 **공개와 비공개로 나눠요.** 다른 사람의 저작물, 개인정보, 회사 내부 자료가 들어간 기록은 `learning_log_private.csv` 에 `private_reason`(사유)과 함께 적어요. 이 파일은 `.gitignore` 에 있어서 PC에만 있어요.
- 실험 입력은 **지어낸 가상 데이터**만 써요. 이 저장소는 공개라서 `experiments/` 도 공개돼요.

## 파일

```
ai_radar.py               수집, 분류, 대시보드
config.toml               피드, 키워드, 주제
learning_log.csv          직접 해본 실험 기록 (공개)
learning_log_private.csv  비공개 실험 기록 + private_reason (PC에만, .gitignore)
data/private_summary.json 비공개 기록의 사유별 개수 (공개, 원문 없음)
digests/                  주간 요약 (/ai-weekly 가 작성)
experiments/              실험 폴더 (/ai-try 가 준비, 결과·results.md 는 내가 작성)
data/items.json           수집한 글 (자동 생성)
dashboard.html            결과 화면 (자동 생성)
.claude/commands/         /ai-weekly, /ai-try, /ai-log
tests/test_ai_radar.py    가짜 피드 시험
.github/workflows/radar.yml 매일 자동 수집 + GitHub Pages 배포
.gitignore                .venv, dashboard.html, site/ 등 제외
```
