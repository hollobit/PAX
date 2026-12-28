# AGENTS.md — PAX 저장소에서 작업하는 AI 에이전트 지침

이 파일은 사람과 AI 에이전트(Claude Code 크론 세션 포함)가 이 저장소에서 작업할 때
지켜야 할 규칙과 알아야 할 구조를 모아 둔 것이다. 세부 절차는 링크된 문서를 따른다.
공개 저장소이므로 이 파일에는 개인 식별 정보·채팅방 ID·키를 적지 않는다.

## 1. 프로젝트 한 줄 요약

PAX = Threads `공공AX` 태그 + 카카오톡 오픈채팅 "공공AX 네트워크"에서 공공부문 AI 전환 사례를
하루 3회 수집 → AI가 선별·재작성 → 결정적 스크립트가 검증·병합 → GitHub Pages로 공개하는 아카이브.
사이트: https://hollobit.github.io/PAX/

## 2. 저장소 지도

| 경로 | 역할 | 공개 |
|---|---|---|
| `data/cases.json` | 사례 원장(append-only, `{updated_at, cases[]}`) | 공개 |
| `data/community_stats.json` | 커뮤니티 활력 지표 원장 | 공개 |
| `data/raw/`, `data/incoming/`, `data/rejected/`, `data/state.json`, `log.md`, `data/private/`, `data/champion_profiles.json`, `data/reviews/`·`data/review.html`, `.claude/` | 수집 원문·중간 산출·세션 상태·운영 로그 | **비공개(.gitignore)** |
| `scripts/collect_prompt.md` | **일일 수집 절차서(크론 세션이 그대로 따름)** | |
| `scripts/mcp_audit_prompt.md` | MCP 사례 LLM 감사 절차(축 4·5) | |
| `config/rooms.json` | 수집 대상(Threads 태그·카카오 방 이름) | |
| `site/` | 정적 사이트(index·pax3d(3D 지도, three.js)·city3d(여섯 도시 상세 3D 지도, 빌드 `scripts/city3d/`, 원본 타일·.bin은 `data/private/city3d/`)·dashboard·observatory·gap-map·playbook·champions·mcp-review·guidelines·changelog·case/) | 공개 |
| `HISTORY.md` | 공개 연혁 — 주요 기능·운영 변경 시 갱신 | 공개 |
| `.claude/skills/pax-register/` | **사례 단건 등재·보강 스킬**(중복 검사 `preflight.py`·평가 항목·MCP 검증·썸네일·커밋 체크리스트) — 사용자가 URL을 주며 등재를 청하면 이 스킬을 쓴다 | 비공개(로컬) |

## 3. 절대 규칙

1. **비공개 경로를 절대 커밋하지 않는다.** 위 표의 비공개 항목은 .gitignore에 있다.
   초기에 `.claude/`가 커밋됐다가 히스토리를 통째로 지운 전력이 있다.
2. **원문을 공개하지 않는다.** 요약은 AI가 재작성한 문장만, 닉네임·인용부호·연락처 금지.
   `merge`의 익명화 화이트리스트 게이트가 최종 관문이며 우회·완화하지 않는다.
   거부(`data/rejected/`)가 나오면 incoming을 고쳐 1회 재시도한다.
3. **신규 사례는 반드시 `data/incoming/*.json` → `pax.merge` 경로로 들어간다.**
   `data/cases.json`을 손으로 늘리지 않는다. 기존 사례의 필드 보강(case_url·태그·모델 정보 등)은
   원장 편집 후 `pax.publish`로 site 사본을 갱신한다.
4. **재등재 금지 목록(사용자 지시)**: ① 국가인공지능전략위원회 공공AX분과 사례 ② 사례 URL(서비스·저장소·기사 등
   실체 링크)이 없는 단순 소식(인사·발령·모임 후기·동정) ③ 실제 사이트(서비스·저장소)가 없는 언론 보도 기관
   사례 — 기사 링크만 있는 기관 AI 도입·수상 보도는 올리지 않는다(2026-11-24). 수집 시 다시 넣지 않는다.
   반대로 오픈톡에 링크로 공유된 게임은 참고 사례로 등재한다(2026-12-28, 기준은 `collect_prompt.md` §4).
5. **정기 수집은 확인 질문 없이 끝까지 진행한다** — 수집·선별·병합·썸네일·변경기록·커밋·푸시·배포 확인까지.
   단, MCP 검증의 responsible-disclosure 공개(취약점 상세)는 사용자 승인 게이트를 거친다.
6. **크론은 세션 전용이다.** CronCreate 작업은 세션이 끝나면 사라지고 7일 후 만료된다.
   새 세션에서는 `data/state.json`의 `cron.registered_at`보다 **`CronList` 실측**을 먼저 보고,
   비어 있으면 07:00/15:00/23:00 세 건과 오픈톡 현황 알림(06:00) 한 건을 즉시 재등록하고 state·log에 기록한다.
7. **커밋 규칙**: `<type>: <한국어 설명>` (feat/fix/refactor/docs/chore/perf/ci/test). 사례 추가 커밋은 끝에 `(총 N건)`.
   정기 수집 커밋은 `data/cases.json data/community_stats.json data/mcp_reviews.json docs/native/eval_additions.json
   site/data site/thumbs site/case`와, 그 회차에 고친 절차서·스크립트만 담는다. 변경 없으면 커밋하지 않는다.
   푸시 대상은 `main`(Pages 워크플로가 `site/**` 변경 시 배포).
8. **챔피언 데이터**: 공개 프로필 기반. 참고 분류(민간·해외) 계정은 챔피언 추출에서 제외한다.
   프로필 원장(`data/champion_profiles.json`)은 비공개다.

## 4. 파이프라인 명령

순서·명령·주간 점검·MCP 검증은 `scripts/collect_prompt.md` §4~§5가 정본이다(크론 세션이 그대로 따르며,
이 파일과 중복 유지하지 않는다). 수집 후처리는 `PYTHONPATH=scripts python3 -m pax.run post-collect` 한 명령이고,
빌드 순서는 `scripts/pax/run.py`가 정본이다. 테스트: `python3 -m pytest`. 공개 저장소 점검(비공개 경로·채팅방 ID·
비밀 키·깨진 JSON): `python3 scripts/check_repo.py` — 둘 다 푸시마다 CI(`.github/workflows/ci.yml`)가 돌린다.
상단 메뉴(주요·관련 사이트)는 `scripts/sync_nav.py`의 NAV·EXTERNAL 한 곳에서 고친다(사례 상세 페이지도 같은 목록).
기념일 배경(크리스마스 눈 풍경 등)은 `site/season.js`의 `SEASONS` 날짜표와 `site/style.css` "기념일 배경" 구역에서 고친다 — 배경만 바꾸고 본문은 건드리지 않는다(사례 상세 페이지·3D PAX 포함). 미리보기 `?season=이름`, 끄기 `?season=none`.
화면 모드(자동·밝게·어둡게)는 `site/theme.js`가 머리글 오른쪽 위 버튼으로 고르게 하고 `<html data-theme>`로 건다 — 다크 색을 새로 넣을 때는 `@media (prefers-color-scheme: dark)`만 쓰지 말고 `:root[data-theme="dark"]` 짝도 함께 둔다(시스템 설정과 사이트 선택 둘 다 따르도록).
원장 교차 점검: `PYTHONPATH=scripts python3 -m pax.ledger`.
AX혁신 스토어 출처: `scripts/sync_axstore.py`(후처리 `axstore` 단계)가 스토어 공개 목록을 받아 같은 저장소 사례에 `axstore_url`을 붙이고
`site/data/axstore.json`(관측소 "AX혁신 스토어와 PAX")을 쓴다 — 카드 배지·목록 출처 필터('AX혁신 스토어')가 이 값을 쓴다. 스토어 `namespace`에는 실명이 있어
공개 산출물에는 기관 부분만 쓴다. 스토어에서 선별 등재한 사례는 `source: "axstore"`(절차는 `collect_prompt.md` 주간 점검).
디자인 패턴 자료(PAX-DP 사례별 태깅·카탈로그) 갱신: `PYTHONPATH=scripts python3 scripts/sync_patterns.py --src <원본 작업 저장소>` → `data/patterns/` — 책이 개정될 때만 손으로 돌리고, 상세 페이지는 다음 후처리에서 반영된다. 카카오 워치독 등록(새 기기): `bash scripts/launchd/install_watchdog.sh`.
오픈톡 현황 알림: `bash scripts/kakao_digest.sh` — 전날까지의 현황(사례·챔피언·가입자·동영상·뉴스)과 전날 변경 기록을
"공공AX 네트워크" 방에 하루 한 번 보낸다(세션 크론 06:00, 사용자 지시 2026-10-21). 본문은 `scripts/kakao_digest.py`,
전송은 `scripts/kakao_send.applescript`(이름 정확히 일치·창 제목 재확인), 보낸 뒤 로컬 DB에서 도착을 확인해 중복을 막는다.
손쉬운 사용 권한이 필요해 launchd로는 못 돌린다. 잠긴 화면 뒤로는 UI 자동화가 안 되므로 `scripts/kakao_keepawake.sh`가
세션에 묶인 `caffeinate -di`로 자동 잠금을 막고(수집 크론이 매 회차 확인), 그래도 잠겨 있으면 digest가 정오까지 잠금 해제를
기다렸다 보낸다(크론은 백그라운드로 실행). 시험은 `--me`(나와의 채팅). 이 경로 밖에서 오픈톡에 글을 보내지 않는다.
`scripts/collect_receiver.py`는 브라우저 수집분을 로컬 파일로 받는 임시 수신 서버다(확장 출력 차단으로 본문을
못 넘길 때의 대안 — 정기 절차에서는 쓰지 않는다).
배포는 CI가 main에서 성공한 뒤에만 돈다(`pages.yml`). `freshness.yml`이 6시간마다 마지막 원장 커밋(cases·community_stats)이
20시간을 넘었는지 보고, 넘으면 실패 알림을 보낸다 — 세션 크론이 사라졌다는 신호다.

## 5. 사례 스키마

`scripts/pax/schema.py`가 정본(필수·선택 필드, 10분류 어휘). 코드로 알 수 없는 것 하나: `model_dependency`는
관측소 모델 채택률의 분모라서, LLM을 직접 호출하지 않는 도구는 반드시 `없음(비LLM)` 또는 `모델 중립(BYO)`으로 둔다.

## 6. 수집 요령

Threads·카카오톡 실측 요령(DOM 가상화, 확장 출력 차단 우회, 동기화 중단 판별, 원본 저장 형식)은
`scripts/collect_prompt.md` §1~§3에 있다 — 수집 작업을 할 때만 읽으면 된다.

## 7. 기록 규칙 (무엇을 어디에)

| 기록 | 위치 | 언제 |
|---|---|---|
| 수집 결과 한 줄 | `log.md` (비공개) | 매 수집·운영 변경 |
| 사이트 변경 기록 | `site/data/changelog.json` | 신규 사례 병합 시 |
| 공개 연혁 | `HISTORY.md` | 기능 추가·운영 방식 변경·보고서 발행 |
| 에이전트 규칙 변경 | 이 파일 + `scripts/collect_prompt.md` | 절차·기준이 바뀔 때 |
| 세션 간 기억 | Claude 메모리(`~/.claude/projects/.../memory/`) | 저장소에 없는 운영 맥락 |
