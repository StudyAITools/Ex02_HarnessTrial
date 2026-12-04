---
description: 3단계: 인프라·환경·프로젝트 구조를 세워 로컬과 운영에서 접속되는 빈 앱을 만든다
argument-hint: <앱 이름과 한 줄 설명>
---

# /infra

요청: $ARGUMENTS

1. `.harness/config.json`이 없으면 "이 레포에는 하네스가 설치되어 있지 않다"고 알리고 멈춘다.
2. `.harness/state.json`이 있고 phase가 `idle`이 아니면, 진행 중인 작업(level, phase, name)을 알리고 이어서 할지 묻는다. 새 작업을 덮어쓰지 않는다.
3. **프로젝트 시작 준비**(아래 절, 3-0, D146): config `project_type`이 비어 있을 때만 한다. 채워져 있으면 건너뛴다. state.json을 쓰기 전에 한다.
4. 작업 이름을 영어 kebab-case로 정한다(예: `login-form`). `specs/<이름>/`을 만든다.
5. `.harness/state.json`을 쓴다. state.json이 없으면 Write로 만들고, idle이면 Edit로 바꾼다.
   - `level`: `infra`, `phase`: `plan`, `name`: `<이름>`, `plan`: `specs/<이름>/PLAN.md`
   - 나머지 필드(`design`, `todo`, `release`, `issue`, `current_issue`)는 null. 승인·테스트 기록 필드(`design_approved_at`, `deploy_approved_at`, `last_test`, `test_fail_count`, `last_write_at`)는 null·0으로 두고 건드리지 않는다.
6. h-plan 스킬로 기획을 진행한다. 프로젝트 시작 준비에서 정한 것은 다시 묻지 않는다.

## 프로젝트 시작 준비 (3-0)

1. 요청 글에서 이미 말한 것(프로젝트 종류, 언어·프레임워크, 검사 도구, 배포 프로필)을 먼저 뽑는다. 말한 것은 다시 묻지 않고 "이렇게 이해했다"고 한 줄로 확인만 한다.
2. 남은 것만 **한 번에 하나씩, 추천 답과 함께** 묻는다(h-plan의 `Q<번호>. … / 추천: <답> — <이유>` 형식). 답을 받은 뒤 다음을 묻는다. 하네스가 읽는 값만 묻는다(D150).
   - 프로젝트 종류: 웹앱, 데이터 파이프라인, AI·RAG, 학습용, 기타
   - 언어·프레임워크: 종류에 맞게 추천(언어 규칙 파일과 기획 질문에 쓰임)
   - 검사 도구 세트: 포맷·린트·타입 검사·시험 실행기를 그 언어에 맞게 추천(구현 때 `.harness/commands.md`에 쓰임)
   - 배포 프로필: `local`(로컬 compose로 띄우고 상태 확인까지, 외부 배포 없음) / `external`(외부 플랫폼에 배포). 처음에는 `local`을 추천하고, 실제 서버에 올릴 때 바꿀 수 있다고 알린다(h-finish "배포 프로필 바꾸기", D149). `external`이어도 플랫폼·시크릿은 기획·설계에서 정한다
   - 묻지 않는 것: 학습 모드(기본 끔, `learning_mode: false` 그대로), 자동화 정도·노션 정리처럼 아직 하네스가 읽지 않는 값
3. MCP: Context7·Serena는 묻지 않는다. /harness-copy가 넣은 기본 `.mcp.json`으로 이미 켜져 있다(D147). 이 단계에서 `.mcp.json`은 쓰지 않는다(없으면 그 사실만 알리고 설계 `## 만들 파일`에 넣는다). **DBHub도 묻지 않는다** — 기획에서 DB를 쓰기로 정하면 설계에서 정하고 구현 때 `.mcp.json`에 추가한다(D143). 그 밖의 서버(3-0 표)는 종류상 필요할 때만 추천하고, 새 서버는 4-7 점검과 사람 승인 뒤에 넣는다.
4. 규칙 파일(D74, D81, 4-6-2):
   - 쓰기 직전에 한 번에 알린다: "`.claude/` 아래는 민감 파일이라 승인 창이 N개 뜬다(N = 만들 파일 수). 승인하면 바로 적용하고, 거절하면 설계 단계로 미룬다."
   - 공통: `.claude/rules/common/`이 없으면 `.claude/templates/rules/common/`에서 복사한다.
   - 언어별: 고른 언어마다 `.claude/rules/<언어>/`가 없으면 `coding-style.md`·`testing.md`를 새로 쓴다(필요하면 `patterns.md`·`security.md`). 맨 위 frontmatter `paths:`에 그 언어 파일 확장자, 다음 줄에 `<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->`, 본문 첫 줄에 확장하는 공통 파일(예: "common/coding-style.md를 확장한다"). 내용은 2에서 고른 검사 도구와 그 언어 관례만 짧게. 고르지 않은 언어는 만들지 않는다.
5. config.json에 저장한다: `project_type`, `stack`(`{"languages": [...], "frameworks": [...]}`), `check_tools`(포맷·린트·타입 검사·시험 명령 이름), `deploy_profile`(`local` 또는 `external`), `mcp_enabled`(`["context7", "serena"]`). 나머지 키는 그대로 둔다.
6. 정한 것을 몇 줄로 보여 주고 승인을 따로 받지 않고 4단계로 넘어간다. CLAUDE.md의 규칙 목록은 /infra 구현 때 채운다.
- 규칙 파일 쓰기가 승인 거절이나 민감 파일 보호로 막히면 같은 쓰기를 되풀이하지 않는다. config는 저장하고, 막힌 규칙 파일은 설계 `## 만들 파일`에 넣어 구현 때 만든다. Bash·스크립트로 보호를 피해 쓰지 않는다.
