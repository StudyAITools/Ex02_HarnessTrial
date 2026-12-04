# TODO: webapp-infra

> 상위 이슈: #1
> 항목 하나 = 하위 이슈 하나 = 브랜치 하나. 세로 조각(한 항목이 DB·API·화면·시험을 끝까지 관통)으로 나눈다.
> AFK = 사람 없이 진행, HITL = 시작 전에 사람 판단이 필요. AFK를 우선한다.
> /infra라 업무 기능이 없다. 그래서 "한 층을 시험까지 끝까지" 세운 뒤 compose로 세 층을 잇는 순서로 나눈다. 각 항목이 끝나면 그 시점의 commands.md 명령이 모두 통과한다.

| # | 항목 | 선행 작업 | AFK/HITL | 라벨 | 완료 조건 | 검증 방법 | 이슈 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 백엔드 뼈대: Gradle(Kotlin DSL)·Spring Boot·Actuator·Flyway·JPA, Docker 래퍼 `scripts/backend.sh`, 캐시 `.cache/gradle`, Spotless·Checkstyle·PMD, `docker/db-init/` 두 스크립트(시험이 같은 스크립트로 계정을 만든다), Testcontainers 시험 B1~B4, `.harness/commands.md`(`## 테스트` 절에 백엔드 줄), `.gitignore` | 없음 | AFK | backend, test, infra | 호스트 JDK 없이 `scripts/backend.sh ./gradlew check`가 통과한다. B1~B4가 먼저 실패했다가 통과한다. `02-dbhub-readonly.sh`는 `FOR ROLE app` 기본 권한으로 만든다(하네스 템플릿은 그대로). `.cache/`가 커밋 대상에 없다 | `scripts/backend.sh ./gradlew check` 실행 출력, 기동 점검 S0, `git ls-files .cache`가 비어 있음 | #2 |
| 2 | 프론트엔드 뼈대: Vite React TS 빈 화면, `scripts/frontend.sh`, 캐시 `.cache/npm`, ESLint(no-unused-vars)·Prettier·`tsc -b`(noUnused*)·Vitest, 시험 F1, commands.md(프론트엔드 줄) | 없음 | AFK | frontend, test, infra | 호스트 Node 없이 `scripts/frontend.sh npm run check`가 통과한다. F1이 먼저 실패했다가 통과한다 | `scripts/frontend.sh npm run check` 실행 출력 | #3 |
| 3 | compose로 세 층 잇기: 두 Dockerfile 실행 단계, `frontend/nginx.conf`, `compose.yaml`(10절: healthcheck·depends_on·환경 변수), `.env.example`, `scripts/smoke.sh`, DBHub(`.mcp.json` 항목, `.harness/dbhub.toml`, config `mcp_enabled`), commands.md(실행·기동 점검) | 1, 2 | HITL | infra, backend, frontend | `docker compose up -d --build` 뒤 `scripts/smoke.sh`가 S1~S8을 모두 통과한다. #2 PR에 먼저 들어간 backend Dockerfile의 build·runtime 단계도 이때 처음 검증한다. Dockerfile 기본 이미지 태그를 패치 버전까지 고정한다(Dependabot이 올릴 대상) | `scripts/smoke.sh` 실행 출력, DBHub `SELECT 1` | #4 |
| 4 | CI·Dependabot·문서: `ci.yml`·`deploy.yml`(캐시 두 개, 언어 준비 없음, Gradle wrapper 검증 단계, deploy에 "명령 없으면 실패" 검사), `.github/dependabot.yml`(주 1회·묶음·상한), Dependabot 보안 알림·보안 업데이트 켜기(레포 설정), `CLAUDE.md`(구조 지도·규칙 목록), `README.md`(실행·시험·`down -v` 데이터 삭제 경고·Postgres 버전 두 곳·DBHub npx 예외), 언어 규칙 파일 두 개와 config `check_tools` 갱신(Java 규칙에 PMD 한계 적기: `unused…` 이름은 건너뜀, 어노테이션 붙은 클래스의 private 필드는 보고 안 함. TS 규칙에 TypeScript를 typescript-eslint 지원 범위(<6.1)로 고정한 이유) | 1, 2 | HITL | infra | PR에서 CI가 초록이다(캐시 저장 확인). dependabot.yml이 GitHub에서 오류 없이 읽힌다. 보안 알림·보안 업데이트가 켜져 있다 | PR의 CI 실행 결과(`gh pr checks`), 레포 Insights → Dependency graph → Dependabot 상태, `gh api repos/StudyAITools/Ex02_HarnessTrial/vulnerability-alerts`(204) | #5 |

- 3이 HITL인 이유: 사람이 로컬 `.env`에 비밀번호 세 개와 `DBHUB_DSN`을 넣어야 하고, DBHub MCP를 켜려면 Claude Code 세션을 다시 시작해 프로젝트 MCP 승인 창에 답해야 한다.
- 4가 HITL인 이유: 보안 알림·보안 업데이트는 레포 설정을 바꾸는 일이라, 사람이 Settings에서 켜거나 사람이 확인한 뒤 `gh api`로 켠다.
- 4는 1·2가 끝나면 3과 따로 진행할 수 있다(CI는 compose를 띄우지 않는다).
