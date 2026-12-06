---
description: 직접 해본 AI 실험을 learning_log.csv에 기록해요
argument-hint: [해본 것을 자유롭게 적거나, experiments/폴더이름]
---

내가 직접 해본 AI 실험을 `learning_log.csv` 에 한 줄 추가해 주세요.

내가 적은 내용: $ARGUMENTS

0. 위 내용이 `experiments/...` 폴더 경로이면 (`/ai-try` 로 준비한 실험):
   - 그 폴더의 `results.md` 와 `README.md` 를 읽으세요. 폴더나 파일이 없으면 경로를 다시 알려 달라고 하세요.
   - `results.md` 가 비어 있거나, 결과 칸(실제로 쓴 모델·도구와 날짜, A/B 점수표, 잘된 점, 안된 점, 고객에게 주는 시사점, 걸린 시간) 중 하나라도 비어 있으면 **기록하지 말고** "results.md 를 먼저 채워주세요"라고만 안내하세요. 어떤 칸이 비었는지 알려 주세요. 빈 칸을 README 나 추측으로 채우지 마세요.
   - 칸은 이렇게 채우세요. results.md 와 README.md 에 적힌 내용만 쓰고, 없는 결과나 숫자는 지어내지 마세요.
     - date: results.md 에 적힌 실험 날짜 (없으면 오늘)
     - topic: README.md 의 실험 내용으로 아래 1번 규칙대로
     - source_link: README.md 의 "계기가 된 글" 링크 (링크가 없으면 비워 두기)
     - what_i_tried: README.md 의 비교 대상(A안 vs B안) + results.md 의 실제로 쓴 모델·도구. 끝에 `(experiments/폴더이름)` 을 붙이기
     - result: results.md 의 A/B 점수표 요약, 잘된 점, 안된 점 (잘 안 된 것도 그대로)
     - takeaway_for_customers: results.md 의 고객에게 주는 시사점
     - time_min: results.md 의 걸린 시간 (분)
   - 그다음 2, 3번으로 가세요.
1. 내용에서 아래 칸을 채우세요. 내가 말하지 않은 결과나 숫자는 지어내지 말고, 빠진 칸이 있으면 짧게 물어보세요 (최대 2개 질문).
   - date: 오늘 날짜 (YYYY-MM-DD)
   - topic: config.toml 의 [topics] 이름 중 가장 가까운 것
   - source_link: 계기가 된 글 링크 (data/items.json 에서 찾을 수 있으면 넣고, 없으면 비워 두기)
   - what_i_tried: 무엇을, 어떤 도구로 해봤는지
   - result: 실제로 나온 결과 (잘 안 된 것도 그대로)
   - takeaway_for_customers: 기업 고객에게 어떻게 설명하거나 제안할지 한 문장
   - time_min: 걸린 시간 (분)
1-1. 공개해도 되는지 판단하세요. 이 저장소와 대시보드는 공개예요.
   - 다른 사람의 영상·음성·글 같은 저작물을 편집·복제·번역한 기록, 가족이나 고객 등 개인정보가 들어간 기록, 회사 내부 자료가 들어간 기록이면 `learning_log.csv` 대신 `learning_log_private.csv` 에 추가하고, 마지막 칸 `private_reason` 에 사유를 짧게 적으세요 (기존 사유와 같은 표현을 쓰기).
   - 협력사·제조사·브랜드·회사 이름, 내부 번호, 실제 고객 정보는 공개 기록에 쓰지 말고 일반 표현으로 바꾸세요 (예: "협력사", "욕실 브랜드", "이전 회사").
   - 판단이 애매하면 어느 파일에 넣을지 물어보세요.
2. CSV 형식을 지켜서 추가하세요 (쉼표가 있으면 따옴표로 감싸기). 기존 줄은 건드리지 마세요.
3. `uv run ai_radar.py --dashboard-only` 로 대시보드를 갱신하고, 추가한 줄과 어느 파일에 넣었는지 보여 주세요. 비공개에 넣었으면 `data/private_summary.json` 이 바뀌었다고 알려 주세요.
