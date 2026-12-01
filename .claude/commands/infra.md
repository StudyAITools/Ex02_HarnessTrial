---
description: 3단계: 인프라·환경·프로젝트 구조를 세워 로컬과 운영에서 접속되는 빈 앱을 만든다
argument-hint: <앱 이름과 한 줄 설명>
---

# /infra

요청: $ARGUMENTS

1. `.harness/config.json`이 없으면 "이 레포에는 하네스가 설치되어 있지 않다"고 알리고 멈춘다.
2. `.harness/state.json`이 있고 phase가 `idle`이 아니면, 진행 중인 작업(level, phase, name)을 알리고 이어서 할지 묻는다. 새 작업을 덮어쓰지 않는다.
3. 작업 이름을 영어 kebab-case로 정한다(예: `login-form`). `specs/<이름>/`을 만든다.
4. `.harness/state.json`을 쓴다. state.json이 없으면 Write로 만들고, idle이면 Edit로 바꾼다.
   - `level`: `infra`, `phase`: `plan`, `name`: `<이름>`, `plan`: `specs/<이름>/PLAN.md`
   - 나머지 필드(`design`, `todo`, `release`, `issue`, `current_issue`)는 null. 승인·테스트 기록 필드(`design_approved_at`, `deploy_approved_at`, `last_test`, `test_fail_count`, `last_write_at`)는 null·0으로 두고 건드리지 않는다.
5. h-plan 스킬로 기획을 진행한다.
