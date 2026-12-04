---
name: h-plan
description: 하네스가 설치된 앱 레포(.harness/config.json이 있는 레포)에서 /infra·/feature·/tweak의 기획 단계를 진행한다. 한 번에 한 질문씩 추천 답과 함께 묻고 specs/<이름>/PLAN.md(/infra는 INTENT.md도)를 채운 뒤, 승인을 따로 받지 않고 설계로 넘어간다(/tweak은 PLAN 승인을 기다린다). .harness/config.json이 없는 레포에서는 쓰지 않는다.
---
<!-- 출처: mattpocock/skills skills/productivity/grilling (MIT, 6f7f783) — 질문마다 추천 답, 사실은 직접 찾기
     addyosmani/agent-skills skills/interview-me, spec-driven-development (MIT, e997ac5) — 한 번에 한 질문, 범위 밖 명시
     obra/superpowers skills/brainstorming (MIT, 22f0b46) — 코드 전 설계 대화
     garrytan/gstack office-hours (MIT, e6dd567) — "사용자가 얻는 것" 질문만
     원본의 여러 질문 한 라운드, 시각화 서버, 셸 전처리는 가져오지 않음 -->

# h-plan — 기획

## 시작

- `.harness/state.json`이 phase `plan`인지 확인한다. 아니면 커맨드(/infra·/feature·/tweak)가 시작 절차를 먼저 하게 한다.
- 템플릿을 `specs/<이름>/PLAN.md`로 복사해 채운다: `.claude/templates/PLAN-<level>.md`. /infra는 프로젝트 루트에 `INTENT.md`도 템플릿으로 만든다.
- `.harness/config.json`에서 정한 것(프로젝트 종류, MCP 등)은 다시 묻지 않는다.

## 묻는 방법

- **한 번에 한 질문.** 답을 받은 뒤 다음 질문을 정한다. 앞 답에 따라 뒤 질문이 바뀐다.
- 질문마다 **추천 답**을 붙여 사용자가 고르기만 하면 되게 한다. 형식:
  ```
  Q3. <질문>
  추천: <답> — <이유 한 줄>
  ```
- 코드·설정·문서로 알 수 있는 사실은 묻지 않고 직접 찾아서 "이렇게 확인했다"고만 말한다. 사람에게는 결정만 묻는다.
- 사용자가 모르겠다고 하면 합리적인 기본값으로 채우고 PLAN.md의 "가정함"에 적는다.
- 기대 동작이 불명확하면 임의로 정하지 않고 묻는다.

| 범위 | 질문 | 끝나는 조건 |
| --- | --- | --- |
| /infra | 만들 앱 한 줄, 용도, 사용자 흐름, 완료 기준, 백엔드, 프론트엔드, DB, 로컬 실행 환경, 배포처(config `deploy_profile`이 `external`일 때만, `local`이면 묻지 않음), CI/CD, 범위 밖. 3-0에서 config에 저장한 언어·검사 도구·배포 프로필은 묻지 않는다 | 최대 12개 (config `question_limits.infra`) |
| /feature | 사용자 스토리(누가·무엇을·왜), 주요 흐름, 예외 상황, 하지 않을 것, 완료 기준(Given-When-Then). 영향받는 기존 기능은 묻지 않고 코드에서 찾는다 | 틀을 다 채우면 끝 |
| /tweak | 바꿀 파일·위치, 바꿀 내용, 확인할 테스트 | 최대 2개. 요청이 명확하면 질문 없이 확인만 |

## 선택지 비교

배포처·DB·인증·스토리지처럼 선택지가 있는 항목은 답만 받지 않는다. 작은 서비스(Render, Supabase, Vercel 등)부터 AWS·Google Cloud까지 2~3개 대안을 표로 비교하고 용도에 맞는 추천 하나를 짚는다.

| 대안 | 월 예상 비용 | 장점 | 단점 | 확장성 | 무료 제한·약관 주의 |
| --- | --- | --- | --- | --- | --- |

요금과 무료 제한은 공식 가격 페이지를 확인하고 확인 날짜를 적는다. 기억으로 쓰지 않는다. 확인 결과는 한두 줄로 짧게.

## 끝내기

1. 빈칸, "미정"이나 추측으로 채운 항목, 서로 충돌하는 조건이 없는지 점검한다. 남으면 질문부터 한다.
2. **/feature·/infra**: 따로 승인받지 않는다. state.json의 phase를 Edit로 `plan` → `design`으로 바꾸고 설계(h-design)로 이어 간다. PLAN.md는 설계 승인 때 DESIGN.md와 함께 보여 준다. h-design 스킬이 아직 없으면 그 사실을 알리고 멈춘다.
3. **/tweak**: PLAN.md 세 줄과 `## 만들 파일`을 보여 주고, 사람이 `/approve`를 입력하기를 기다린다.

승인 필드와 승인 뒤 phase는 모델이 쓸 수 없다(훅이 막음). 승인은 사람이 `/approve`를 입력할 때만 기록된다.

## 변명 반박표

| 핑계 | 반박 |
| --- | --- |
| "빨리 끝내려고 질문을 한꺼번에" | 한 번에 한 질문. 앞 답이 뒤 질문을 바꾼다 |
| "코드를 보면 알 텐데 일단 물어보자" | 알 수 있는 사실은 직접 찾는다. 사람에게는 결정만 묻는다 |
| "가격은 대충 알고 있다" | 공식 가격 페이지를 확인하고 날짜를 적는다 |
| "빈칸은 설계에서 채우면 된다" | 빈칸·충돌이 남으면 설계로 넘어가지 않는다 |
| "기획도 승인받는 게 안전하다" | /feature·/infra의 승인은 설계 승인 하나다(D42). 묻지 말고 설계로 간다 |
