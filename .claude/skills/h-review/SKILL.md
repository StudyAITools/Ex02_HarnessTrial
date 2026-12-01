---
name: h-review
description: "하네스가 설치된 앱 레포(.harness/config.json이 있는 레포)에서 PR이 열린 뒤 리뷰 단계를 진행한다. reviewer 서브에이전트(기본 haiku, 민감한 파일이 바뀌면 sonnet)에게 명세 대비 리뷰를 맡기고, 필수 의견만 고친 뒤 넘어간다. 화면이 있으면 Playwright로 흐름 하나를 확인한다. config.json이 없는 레포에서는 쓰지 않는다."
---
<!-- 출처(모두 MIT): addyosmani/agent-skills agents/code-reviewer.md·skills/security-and-hardening (e997ac5) — 5축 리뷰, 보안 점검
     garrytan/gstack review (e6dd567, 읽기만) — 치명 먼저 보는 순서, 자동 수정 없이 보고. 원본의 `!` 전처리(전역 스크립트 실행)는 가져오지 않음 -->

# h-review — 리뷰

PR이 열려 phase가 `pr_open`이면 `review`로 바꾸고 시작한다. 리뷰는 PR이 열릴 때 한 번만 한다(그 사이 커밋은 린트·시험만, D59).

1. **모델 고르기**(D60, D128): `git diff --name-only <기준 브랜치>...HEAD`의 파일이 config `review_sensitive_paths`에 걸리면 sonnet, 아니면 haiku(reviewer 기본값)로 부른다.
2. **reviewer 부르기**: reviewer는 명령을 실행하지 못한다(읽기 전용). 그래서 먼저 `git diff <기준 브랜치>...HEAD`를 `.harness/logs/review.diff`에 저장하고, h-verify의 마지막 시험 결과(state.json `last_test`)와 함께 넘긴다. Agent 도구로 reviewer를 "PR 리뷰" 모드로 부르며 diff 파일 경로, PLAN·DESIGN 경로, 이 PR의 하위 이슈를 알린다. PR 하나에 한 번만 부른다(D59).
3. **브라우저 확인**(화면이 있을 때만, 3-4): /infra는 첫 화면과 연결 상태, /feature는 핵심 사용자 흐름 하나. Playwright CLI(`npx -y @playwright/cli@0.1.25 open <주소>` → `snapshot`, 명령은 `.claude/templates/MCP.md`)로 화면 구조를 텍스트로 확인하고, 스크린샷은 레이아웃 확인이 필요할 때만. 확인한 흐름은 Playwright 시험 파일로 저장한다. 설치돼 있지 않으면 건너뛰고 그 사실을 적는다.
4. **정리**: 의견을 필수·선택·참고로 사용자에게 보여 준다. **필수만 고친다** — phase를 `implement`로 되돌려 같은 브랜치에서 고치고, 검증·push를 다시 거친다. 선택·참고는 고치지 않고 PR 댓글이나 HANDOFF에 남긴다.
5. 필수가 없으면 h-finish(출시 체크리스트)로 넘긴다. GitHub의 Claude PR Assistant 리뷰가 따로 있으면 그 필수 의견도 같이 본다.

- 리뷰어는 자동으로 고치지 않는다. 고치는 것은 이 스킬이 필수 항목만 한다.
- DB 변경이 있으면 마이그레이션 안전 점검(D65) 결과를 PR과 RELEASE.md의 되돌리는 방법에 적는다.

## 변명 반박표

| 핑계 | 반박 |
| --- | --- |
| "내가 짠 코드라 내가 리뷰해도 된다" | 스스로 채점하지 않는다. reviewer에게 맡긴다 |
| "선택 의견도 다 고치자" | 필수만 고친다. 나머지는 범위를 키운다 |
| "작은 PR이니 sonnet은 아깝다" | 민감한 경로가 바뀌었으면 sonnet이 규칙이다 |
