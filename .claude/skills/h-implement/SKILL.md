---
name: h-implement
description: "하네스가 설치된 앱 레포(.harness/config.json이 있는 레포)에서 설계 승인 뒤 구현 단계를 진행한다. TODO 항목(하위 이슈) 하나마다 브랜치를 따고, 실패하는 시험부터 쓰고 통과할 만큼만 구현해 커밋한다. 인프라는 기동 점검으로 확인한다. config.json이 없는 레포에서는 쓰지 않는다."
---
<!-- 출처(모두 MIT): addyosmani/agent-skills skills/incremental-implementation (e997ac5) — 얇은 조각, 조각마다 확인
     obra/superpowers skills/test-driven-development (22f0b46) — 실패하는 시험 먼저, 최소 구현.
     원본의 구현용 서브에이전트·git worktree 병렬 작업은 가져오지 않음(3-3, D14) -->

# h-implement — 구현

phase가 `design_approved`(처음)나 `implement`일 때 쓴다. 승인 전에는 코드를 쓸 수 없다(훅이 막음).

## 이슈 하나씩

1. TODO.md에서 선행 작업이 끝난 다음 항목을 고른다. HITL이면 시작 전에 필요한 결정만 한 번 묻는다(추천 답 포함).
2. main에서 브랜치를 딴다: `git switch -c <이슈번호>-<짧은-이름>`(원격이 없으면 `<TODO번호>-<이름>`). state.json `current_issue`를 채우고 phase를 `implement`로 둔다.
3. 시작 전에 HANDOFF.md, 명세, 선행 작업 칸을 읽고, 필요한 코드는 Serena(켜져 있으면)나 검색으로 찾아 읽는다. 앞 기능은 대화 기억이 아니라 코드와 메모로 안다.
4. 작은 조각으로:
   - 실패하는 시험을 먼저 쓰고 실행해 실패를 본다(record_test.py가 기록).
   - 통과할 만큼만 구현한다. 프로젝트 버전의 공식 문서는 Context7로, 비슷한 함수가 있는지는 Serena로 확인한다.
   - 시험을 다시 실행해 통과를 본다. 시험 명령은 `.harness/commands.md`의 것을 쓰고, 파이프(`| tail`)로 결과를 가리지 않는다.
   - 커밋: TODO 항목 하나 또는 고치는 오류 하나가 커밋 하나(D46).
5. 설정·인프라 파일은 시험 대신 기동 점검(서버가 뜨는지, 화면이 열리는지, DB에 붙는지)으로 확인한다. /infra가 끝나면 `.harness/commands.md`를 만든다: `## 테스트`, `## 커밋 전 검사`, `## 빌드`, `## 실행` 제목 아래 실제 명령(D47). 시험·커밋 전 검사 명령은 config `check_tools`(3-0에서 고른 검사 도구)로 만든다. 배포 플랫폼을 연결하면 `.github/workflows/deploy.yml`의 "운영 시크릿 확인" 단계에 DESIGN 환경 변수 표에서 운영 값 위치가 GitHub Secrets인 이름을 `<이름>: ${{ secrets.<이름> }}`로 하나씩 적고 `REQUIRED_SECRETS`에도 같은 이름을 적는다. 시크릿 전체를 한꺼번에 넘기는 식은 쓰지 않는다(D139, GitHub이 악성으로 보고 붙잡는다). DB를 쓰면 설계대로 DBHub를 켠다(D143): 기존 `.mcp.json`(Context7·Serena 기본, D147)에 dbhub 항목을 더하고 `.harness/dbhub.toml`·읽기 전용 계정 초기화를 만들고, `.env`(커밋 안 됨)에 로컬 DB 읽기 전용 계정의 `DBHUB_DSN`을 넣도록 사람에게 안내한다(값은 묻지 않음). DB를 띄운 뒤 DBHub로 한 번 조회해 붙는지 기동 점검하고, 새 MCP 서버는 다음 세션에서 승인 창이 뜬다고 알린다.
6. 시험 명세로 쓴 시험을 바꿔야 하면 멈추지 않고 바꾼 시험과 이유를 `.harness/test-changes.md`에 적는다(D48).
7. 같은 시험이 3번 실패하면 멈추고 원인과 시도한 것을 보고한다(종료 훅이 요구함).
8. 끝나면 phase를 `verify`로 바꾸고 h-verify로 넘긴다.

- `## 만들 파일` 밖의 파일을 바꿔야 하면 훅 알림을 무시하지 말고 사용자에게 명세 수정을 제안한다.
- 구현용 서브에이전트와 git worktree 병렬 작업은 쓰지 않는다.

## 변명 반박표

| 핑계 | 반박 |
| --- | --- |
| "간단하니 시험은 나중에" | 시험 명세는 구현 전이 규칙이다. 실패하는 시험부터 |
| "명세엔 없지만 있으면 좋아서" | 명세 밖 코드는 쓰지 않고 제안만 한다 |
| "돌려 봤다고 치고 커밋" | 실행 출력이 기록되지 않으면 종료 훅이 막는다 |
| "한 번에 다 짜고 시험은 끝에" | 조각마다 시험 → 구현 → 통과 → 커밋 |
