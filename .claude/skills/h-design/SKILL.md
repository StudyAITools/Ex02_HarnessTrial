---
name: h-design
description: "하네스가 설치된 앱 레포(.harness/config.json이 있는 레포)에서 /infra·/feature의 설계 단계를 진행한다. h-plan이 끝나 phase가 design이 되면 DESIGN.md·TODO.md를 쓰고 reviewer로 문서 간 일치를 검사한 뒤 사람의 /approve(설계 승인)를 기다린다. 승인 뒤에는 상위·하위 이슈와 칸반을 만들고 h-implement로 넘긴다. config.json이 없는 레포에서는 쓰지 않는다."
---
<!-- 출처(모두 MIT): obra/superpowers skills/writing-plans (22f0b46) — 코드 전에 파일·시험이 정해진 계획
     addyosmani/agent-skills skills/planning-and-task-breakdown, api-and-interface-design (e997ac5) — 작업 분해, API 계약
     mattpocock/skills skills/engineering/to-tickets (6f7f783) — 세로 조각, 선행 조각, AFK/HITL
     github/spec-kit analyze — 문서 간 일치 검사(D40). 원본의 실행 단계 묘사·서브에이전트 구현 위임은 가져오지 않음 -->

# h-design — 설계

`.harness/config.json`이 없거나 state.json phase가 `design`이 아니면 쓰지 않는다. (/tweak은 설계가 없다.)

## 승인 전

1. 템플릿을 복사해 채운다: `.claude/templates/DESIGN-<level>.md` → `specs/<이름>/DESIGN.md`, `TODO.md` → `specs/<이름>/TODO.md`.
2. 범위별 필수 항목(3-2)을 채운다. PLAN.md의 인수 조건이 그대로 시험 명세가 된다.
   - /feature: 영향 범위는 Serena(설정돼 있으면)나 검색으로 기존 코드와 그 기존 시험을 찾는다. DB 변경이 있으면 DBHub로 실제 스키마를 본다(켜져 있을 때).
   - /infra에서 DB를 쓰기로 정했으면 DBHub를 따로 묻지 않고 넣는다(D143): `## 만들 파일`에 `.mcp.json`(dbhub 항목, `mcp-servers.json`에서), `.harness/dbhub.toml`(`templates/dbhub.toml`: lazy·읽기 전용·행 수 제한), 로컬 compose DB의 읽기 전용 계정 초기화(`templates/db-readonly-init.sh`). 환경 변수 표에 `DBHUB_RO_PASSWORD`·`DBHUB_DSN`을 "로컬 `.env`만, 운영 없음"으로 적는다. 운영 DB 주소는 넣지 않는다.
   - `## 만들 파일`은 한 줄에 경로 하나. 목록 밖 파일은 나중에 훅이 알린다.
   - TODO는 세로 조각(한 항목이 DB·API·화면·시험을 끝까지), 항목마다 선행 작업·AFK/HITL·라벨.
3. 환경 변수 표를 채우고 `.env.example`(이름만)을 만든다. 값마다 사람이 할 일을 단계별로 안내한다(3-2, D95): 로컬 `.env`에 넣기 / GitHub Secrets에 넣기(Settings → Secrets and variables → Actions, 또는 `gh secret set <이름> -R StudyAITools/<레포>`). 값 자체는 묻지 않는다.
4. state.json의 `design`·`todo`에 두 문서 경로를 Edit로 연결한다. 연결하지 않으면 설계 승인이 기록되지 않는다(D103).
5. reviewer 서브에이전트를 "설계 검토" 모드로 부른다(Agent 도구, subagent_type reviewer). 필수 의견은 고친 뒤 다시 검토받는다.
6. 사람에게 한 번에 보여 준다: PLAN.md, DESIGN.md, TODO.md 요약, reviewer 결과, "가정함" 모음, 환경 변수 안내. 그리고 **`/approve`를 입력해 달라고 하고 멈춘다.** 승인은 사람만 기록할 수 있다.

## 승인 뒤 (phase design_approved)

1. GitHub 원격이 없으면 이슈 단계를 건너뛰고 그 사실을 알린다.
2. 라벨이 없으면 만든다: frontend, backend, test, infra, AFK, HITL, 범위(infra·feature·tweak).
3. 상위 이슈(`.claude/templates/github/ISSUE_TEMPLATE/epic.md` 형식)와 TODO 항목마다 하위 이슈(task.md 형식)를 만들고 TODO.md의 이슈 칸과 state.json `issue`를 채운다. 본문에 `@`멘션을 넣지 않는다.
4. 칸반: config `kanban_board`가 있으면 "할 일"에 넣는다. 비어 있으면 건너뛰고 만드는 법만 안내한다(D130): `gh project create --owner StudyAITools --title <이름>` 뒤 번호를 config에 적는다.
5. phase를 `implement`로 바꾸고 h-implement로 넘긴다.

## 변명 반박표

| 핑계 | 반박 |
| --- | --- |
| "작은 기능이라 시험 명세는 구현하면서" | 시험 명세는 구현 전에 정한다(D12). 인수 조건에서 바로 나온다 |
| "파일 목록은 대충, 필요하면 더 만들자" | 목록 밖 파일은 훅이 알린다. 지금 정확히 적는다 |
| "검토는 내가 다시 읽으면 된다" | 스스로 채점하지 않는다. reviewer가 문서 간 일치를 본다(D10) |
| "승인은 형식이니 이어서 구현하자" | 설계 승인은 작업 전 유일한 승인이다. /approve 전에는 멈춘다 |
