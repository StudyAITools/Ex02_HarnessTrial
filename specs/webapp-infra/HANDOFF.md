# HANDOFF: webapp-infra

> 하위 이슈가 끝날 때마다 짧게 갱신한다. 다음 세션은 이 파일과 TODO.md부터 읽는다.
> 앞 기능은 대화 기억이 아니라 실제 코드와 이 메모로 안다.

## 끝낸 것
- #2 백엔드 뼈대(Spring Boot 4.2.0, Actuator health 상태만, Flyway 0개, Testcontainers 시험 B1~B4, Docker 래퍼) — 브랜치 `2-backend-skeleton` → PR #6(base `infra/webapp-infra`). CI 통과(러너에서도 Testcontainers 동작), reviewer 통과(필수 0)
- PR #6은 사용자가 GitHub에서 병합했다(merge commit e9c1e3d, 2026-12-05).
- #3 프론트엔드 빈 화면(Vite 8, React 19, TypeScript 6.0.3, Vitest 5, ESLint 10) — PR #7, 사용자가 병합(06b28da, 2026-12-05)
- #4 compose로 세 층 잇기(web nginx → backend → db, `.env`, smoke S1~S8, DBHub 설정) — PR #8, 사용자가 병합(96502ef, 2026-12-05). DBHub MCP `SELECT 1` 확인을 PR #8 댓글로 남김
- #5 CI 캐시·wrapper 검증·Dependabot(docker-compose 포함)·보안 업데이트·문서·B5 — 브랜치 `5-ci-docs` → PR #9(base `infra/webapp-infra`). CI 통과, 캐시 저장·복원 확인. 보안 알림·보안 업데이트 켜짐. 사용자가 병합(8c5858b, 2026-12-05)

- **/infra 완료**: 출시 PR #10(`infra/webapp-infra` → main)을 운영 배포 승인(2026-12-05 02:45) 뒤 사용자가 merge commit으로 병합했다(0f142f8). 통합 브랜치는 지웠다. 이슈 #1~#5 닫힘.
  - main deploy 실행: test 통과(wrapper 검증·시험), profile `local`, deploy job 건너뜀. 이전 main deploy 실패 6번은 `.harness/commands.md`가 없던 때의 `FileNotFoundError`였다.
  - 병합된 main으로 로컬 compose: 상태 확인 `200 {"status":"UP"}`, 첫 화면 200.
  - Dependabot이 main 설정으로 돌았다(생태계 5개 모두 success). PR 3개가 열렸다(아래 남은 일).

## 브랜치·승인 방식 (사용자 결정, 2026-12-05)
- main에서 통합 브랜치 `infra/webapp-infra`를 만들고, TODO마다 거기서 브랜치를 따서 PR도 통합 브랜치로 보낸다.
- 하위 PR마다 CI와 리뷰는 거치고, 운영 배포 승인은 받지 않는다.
- 모든 TODO가 끝나면 통합 브랜치 → main PR 하나로 출시 체크리스트와 운영 배포 승인을 한 번만 받는다.
- `careful.py`는 `gh pr merge`를 대상 브랜치와 상관없이 막는다. **하위 PR은 병합할 차례가 되면 링크를 주고 멈춘다. 사용자가 GitHub에서 병합한다**(로컬 merge로 대신하지 않는다).
- 기본 브랜치가 아닌 곳으로 병합된 PR의 `Closes #N`은 이슈를 닫지 않는다. 하위 이슈는 main 병합 때 닫히거나 손으로 닫는다.

## 실제로 실행한 검사와 결과
| 명령 | 결과 | 날짜 |
| --- | --- | --- |
| `scripts/backend.sh ./gradlew check` (구현 전) | 실패 9/9 — Red 확인(초기화 스크립트 없음) | 2026-12-04 |
| `scripts/backend.sh ./gradlew check` | 실패 7/10 — `hikari.connection-timeout: 5s` 형식 오류(밀리초 숫자만 받음) | 2026-12-04 |
| `scripts/backend.sh ./gradlew check` | 실패 2/10 — health 응답에 `groups`(probe) 포함 → `probes.enabled: false` | 2026-12-04 |
| `scripts/backend.sh ./gradlew check --rerun-tasks` | 통과 10/10 + Spotless·Checkstyle·PMD | 2026-12-04, 12-05(스크립트 변수 이름 변경 뒤) |
| CI(PR #6, push·pull_request) | 통과 — 러너에서 `Task :test` 실행, `BUILD SUCCESSFUL` | 2026-12-05 |
| `scripts/backend.sh ./gradlew check` (리뷰 반영: B4 SQLState·NOSUPERUSER 시험 추가) | 통과 11/11 | 2026-12-05 |
| `scripts/frontend.sh npm run check` (구현 전) | 실패 — `tsc -b`: `./App` 없음, vitest도 1 file failed (Red). 단 모듈이 없어 실패한 것이지 F1 어설션이 실패한 것은 아니다(리뷰 지적) | 2026-12-05 |
| PR #7 리뷰 반영: `eslint-plugin-react-refresh` 제거(설계에 없음), config `check_tools.typescript.typecheck` → `tsc -b` | `scripts/frontend.sh npm run check` 통과 | 2026-12-05 |
| `scripts/frontend.sh npm run check` | Prettier가 `tsconfig.json` 형식 지적 → `npm run format` 뒤 통과(typecheck·lint·format·시험 2/2) | 2026-12-05 |
| 안 쓰는 코드 검사 확인(임시 코드, 되돌림) | TS: `tsc -b` TS6133·ESLint no-unused-vars 모두 잡음. Java PMD: private 메서드·필드·지역 변수 모두 잡음. 단 이름이 `unused…`면 PMD가 건너뛰고, 어노테이션 붙은 클래스(`@SpringBootApplication`)의 private 필드는 보고하지 않음 | 2026-12-05 |
| `scripts/backend.sh ./gradlew check` (회귀) | 통과 | 2026-12-05 |
| `docker build --target runtime` backend·frontend, `nginx -t` | 둘 다 빌드됨(backend runtime 단계 첫 검증, uid 10001), nginx 설정 검사 통과 | 2026-12-05 |
| `scripts/backend.sh ./gradlew check` (시험 Postgres `17.12-alpine3.24`로 고정 뒤) | 통과 11/11 | 2026-12-05 |
| `scripts/smoke.sh` (compose 없이, Red) | 통과 0·실패 22, exit 1. 처음엔 스택 없이도 통과한 항목 3개(S2 로그·S7 backend 포트·S8 CREATE) → 근거가 있을 때만 통과하게 고침 | 2026-12-05 |
| `docker compose up -d --build` | 기동됨(db healthy → backend → web). buildx 플러그인이 Docker Desktop 경로를 가리키는 깨진 링크여도 compose 빌드는 됨 | 2026-12-05 |
| `scripts/smoke.sh` 1차 | S8 1건 실패: dbhub_ro CREATE가 `read-only transaction`(25006)으로 거부됐는데 스크립트가 `permission denied`만 인정. B4와 같은 기준으로 고침 | 2026-12-05 |
| `scripts/smoke.sh` 2차 | S1~S8 모두 통과 | 2026-12-05 |
| DBHub MCP `SELECT 1, current_user, …`(세션 재시작·승인 뒤) | `ok=1`, `dbhub_ro`, `app`, `read_only=on`. `CREATE TABLE`은 DBHub가 `READONLY_VIOLATION`으로 실행 전에 거부 | 2026-12-05 |
| actionlint 1.7.7 (`ci.yml`, `deploy.yml`) | 오류 없음. 경고 1건: deploy.yml 상태 확인 단계의 안 쓰는 루프 변수 `i`(템플릿 그대로, local 프로필이라 돌지 않음) | 2026-12-05 |
| `dependabot.yml` YAML 파싱 | 설계 8절 표와 같음(gradle·npm 3, docker·actions 2, monday) | 2026-12-05 |
| CI 첫 실행(push, 482da17) | 통과. wrapper 검증 `621008af…` 일치. 캐시 없음 → 끝에 저장(gradle 282MB, npm 37MB) | 2026-12-05 |
| `gh api …/vulnerability-alerts` / `…/automated-security-fixes` | 보안 알림 이미 켜짐(204), 보안 업데이트 꺼짐(`enabled:false`) | 2026-12-05 |
| CI 두 번째 push 실행(c85a6fe) | 통과. Gradle·npm 캐시 복원 성공(1m13s, 첫 실행 1m45s). pull_request 실행은 캐시 미스(PR은 base 브랜치 캐시만 읽음) | 2026-12-05 |
| CI 최신 실행(4b2c9d3, push·pull_request) | 둘 다 통과, 둘 다 캐시 복원(PR 실행은 첫 PR 실행이 저장한 PR 범위 캐시를 읽음). PR에 `.github/dependabot.yml` 검사(dependabot-api) 통과 — 설정 파일 검사는 PR에서 된다(앞서 "main 병합 뒤에만 확인 가능"이라 적은 것은 틀림) | 2026-12-05 |
| 출시 전 검증(통합 브랜치 bf65a08): `scripts/backend.sh ./gradlew check --rerun-tasks` | 통과 12/12(B1 1, B2 5, B3 1, B4 4, B5 1), 실패 0 | 2026-12-05 |
| 출시 전 검증: `scripts/frontend.sh npm run check` | 통과(시험 2/2) | 2026-12-05 |
| 출시 전 검증: `docker compose up -d --build` → `scripts/smoke.sh` | S1~S8 모두 통과. 상태 확인 `200 {"status":"UP"}`, DBHub `SELECT 1` → `dbhub_ro` | 2026-12-05 |
| `git status --porcelain --ignored` / `git ls-files .cache` | `!! .cache/`, 추적 파일 0개 | 2026-12-05 |
| Playwright CLI 0.1.25 `open http://localhost/` → snapshot·console | 제목 "Ex02 Harness Trial", `#root` = `<main></main>`, 콘솔 오류·경고 0 | 2026-12-05 |
| PR #10 CI / reviewer(haiku, 민감 경로 없음) | CI push·pull_request 통과 / 필수 0 | 2026-12-05 |
| `git log -p origin/main..HEAD` 비밀값 모양 검사, `.env` 커밋 이력 | 걸린 줄 없음 / 이력 없음 | 2026-12-05 |
| `gh api -X PUT …/automated-security-fixes`(사용자 승인 뒤) | `{"enabled":true}`. 보안 알림 204 | 2026-12-05 |
| B5 `PostgresImageTagTest` Red(compose 태그를 임시로 17.13으로 바꿈, 되돌림) | 실패: AssertionFailedError(태그 불일치) | 2026-12-05 |
| `scripts/backend.sh ./gradlew check`(B5 추가 뒤) | 통과 12/12 | 2026-12-05 |
| `.env`의 `DBHUB_DSN`으로 psql(TCP, 비밀번호 인증) | `dbhub_ro|1`. `flyway_schema_history` 소유자 app·0행, dbhub_ro가 읽힘(FOR ROLE 기본 권한 확인) | 2026-12-05 |
| `sha256sum gradle-wrapper.jar` vs 공식 `gradle-9.9.3-wrapper.jar.sha256` | 일치 `621008af…3cdaf8` | 2026-12-05 |

## 실패와 원인
- 환경 확인: WSL 안의 Docker Engine 27.4(Docker Desktop 아님), Compose v2.32, 소켓 gid 999, buildx 플러그인 없음(legacy builder 경고 → 래퍼가 빌드 출력을 실패 때만 보여 줌).
- S0 통과: Testcontainers 소켓 공유 + `host-gateway` + `TESTCONTAINERS_HOST_OVERRIDE`가 이 WSL에서 동작한다(대안 B 불필요).
- 설계와 다르게 한 것: 시험 DB 초기화 스크립트를 bind 대신 `withCopyFileToContainer`로 복사(DooD 경로 문제 없음). Spring Boot는 4.0.x가 아니라 최신 4.2.0.
- 설계와 다르게 한 것(#5): CI Gradle 캐시를 `.cache/gradle` 전체가 아니라 `caches`·`wrapper`만 저장(daemon 로그 제외). Dependabot에 `docker-compose` 생태계 추가와 시험 B5(사용자 결정). 둘 다 DESIGN 6·8절·시험 명세에 반영함.
- pre-commit 문제 두 가지(아래 회고 후보 3·4). jar 하나만 사용자 승인을 받아 `--no-verify`로 커밋했다.

## 하네스 회고 후보 (2026-12-05 h-retro가 claude 레포에 "공통 후보" 이슈로 올림)
1. h-design 스킬은 설계 단계에서 `.env.example`을 만들라고 하지만 gate_write 훅이 승인 전 쓰기를 막는다(스킬과 훅 불일치). → TODO 3으로 미룸. → ClaudeStudy #3
2. `templates/db-readonly-init.sh`의 `ALTER DEFAULT PRIVILEGES`에 `FOR ROLE`이 없어, 앱 계정이 만든 테이블을 dbhub_ro가 읽지 못한다. 이 앱 스크립트에서는 `FOR ROLE app`으로 고쳤다(B4가 확인). 템플릿은 그대로 둠. → ClaudeStudy #4
3. `templates/pre-commit`이 스테이징된 파일을 모두 UTF-8 텍스트로 읽어 바이너리(gradle-wrapper.jar)에서 `UnicodeDecodeError`로 멈춘다. 바이너리를 건너뛰어야 한다. → ClaudeStudy #5
4. `templates/pre-commit`의 "값이 들어간 비밀번호" 정규식이 psql 변수 참조(`PASSWORD :'<8자 이상 변수 이름>'`)를 값으로 오인한다. 템플릿 `db-readonly-init.sh` 자체도 그대로 복사하면 걸린다. 이 앱에서는 변수 이름을 `app_pw`·`ro_pw`로 줄였다. → ClaudeStudy #6
5. `check_filelist.py`가 `entry.lstrip("./")`로 경로를 다듬어 점으로 시작하는 파일(`.gitignore`, `.github/...`, `.env.example` 등)이 목록에 있어도 "목록 밖"으로 알린다(`lstrip`은 글자 묶음을 지움). `removeprefix("./")`가 맞다. → ClaudeStudy #7
6. gate_write 훅이 `.claude/hooks/` 문자열이 든 읽기 전용 명령(grep)도 "고칠 수 없다"로 막는다. → ClaudeStudy #8
7. `.harness/commands.md`의 `## 커밋 전 검사` 절은 pre-commit이 모두 실행하므로 파일을 고치는 명령(spotlessApply 등)을 넣으면 안 된다. h-implement 5절에 한 줄 안내가 있으면 좋다. → ClaudeStudy #9
8. **규칙 빈틈: TODO가 여러 개일 때 승인 횟수가 늘어난다.** "하위 이슈 = 브랜치 = PR"이고 main 병합마다 운영 배포 승인이 필요해서, TODO 4개면 승인 4번이 되고 뒤 TODO가 앞 코드를 쓰려면 main 병합을 기다려야 한다. 이 레포는 통합 브랜치 방식으로 풀었다(위 "브랜치·승인 방식"). 하네스 규칙과 h-implement·h-finish·h-review 단계(phase: verify → local_deployed → pr_open → review → merged)가 하위 PR(통합 브랜치 대상)을 다루지 못한다. 통합 브랜치를 정식 방식으로 넣을지 claude 레포에서 정한다. → ClaudeStudy #10
9. `careful.py`의 `check_merge`가 `gh pr merge`·`gh api …/pulls/N/merge`를 대상(base) 브랜치를 보지 않고 운영 배포 승인 전에는 모두 막는다. 로컬 `git merge`는 현재 브랜치가 main일 때만 막는다. 그래서 통합 브랜치로의 PR 병합은 `gh`로는 막히고 로컬 merge로는 열려 있어 일관되지 않다. base가 main·master일 때만 막아야 한다. → ClaudeStudy #11
10. h-review의 "확인한 흐름을 Playwright 시험 파일로 저장"이 만들 파일 목록·새 의존성과 충돌한다 → ClaudeStudy #12
11. h-finish C의 `gh pr merge --squash --delete-branch`가 auto mode 권한 검사에 막혔다(출시 PR #10). 사용자가 GitHub에서 merge commit으로 병합 → ClaudeStudy #13
12. Dependabot 안내에 메이저·비LTS 업데이트 제외가 없다(PR #11~#13) → ClaudeStudy #14
13. 워크플로 템플릿 결함 묶음(deploy 명령 없음 검사, /infra 전 main deploy 실패, SC2034, `issues: write` 범위, 파서 사본) → ClaudeStudy #15
14. 언어 규칙 파일 네 개를 `templates/rules/`로 가져올 후보(D118) → ClaudeStudy #16

## 남은 일
- Dependabot PR 3개(자동 병합 없음, 사람이 정함). 모두 설계가 정한 버전 선을 넘는다:
  - #11 postgres 17.12 → 19.0(compose): **B5가 의도대로 CI를 실패시켰다**(시험 상수 그대로). 메이저 업그레이드는 데이터 볼륨이 호환되지 않아 그대로 병합하면 안 된다.
  - #12 eclipse-temurin 21 → 24(비LTS), node 24 → 26, nginx 1.30 → 1.31(mainline): CI 실패(Gradle 빌드).
  - #13 typescript 6.0.3 → 7.0.2: typescript-eslint 8.74 peer 범위(<6.1) 밖.
  - 권장: 닫고, dependabot.yml에 런타임·DB 이미지와 TypeScript의 메이저 업데이트 `ignore`를 더하는 /tweak을 한다(ClaudeStudy #14).
- 나중에 검토할 리뷰 선택 의견(미반영):
  - PR #8: nginx `proxy_set_header` 세 줄과 compose `name:`이 DESIGN에 없음 / DESIGN 10절 이미지 태그를 `17.12-alpine3.24`로 갱신 / commands.md 빌드 절에 `docker compose build` 없음(README에는 있음) / smoke.sh S6 도중 Ctrl-C면 db가 멈춘 채 남음(`trap`으로 복구) / backend Dockerfile `bootJar -x test`의 `-x test` 불필요 / nginx가 `backend` 이름을 기동 때 한 번만 해석(backend만 재시작하면 502 가능) / S8은 유닉스 소켓 접속이라 비밀번호 인증은 DSN psql 수동 확인이 맡음
  - PR #10(출시 PR, 필수 0): compose의 web 포트가 `0.0.0.0`에 열림(db는 127.0.0.1) → `127.0.0.1:${WEB_PORT:-80}:80` 검토(사람이 정함) / `scripts/frontend.sh`의 `npm ci`가 install 스크립트를 실행함(`--ignore-scripts` 검토) / DESIGN 가정함의 "Spring Boot 4.0.x"(실제 4.2.0) / CLAUDE.md 구조 지도 "B1~B4"(B5 추가됨) / `.claude/rules/*/testing.md`·`.harness/deploy.md`가 만들 파일 목록 밖(testing.md는 3-0에서, deploy.md는 h-finish가 만듦) / `gradle-wrapper.properties`에 `distributionSha256Sum` 없음 / INTENT "Docker만으로"와 smoke의 호스트 curl·DBHub의 호스트 npx(README·DESIGN에 예외 적음)
  - h-review의 "확인한 흐름을 Playwright 시험 파일로 저장"은 하지 않았다: 만들 파일 목록 밖 파일과 새 의존성(`@playwright/test`)이 필요해서. 화면 기능이 생기는 첫 /feature 때 정한다
  - PR #9: deploy.yml의 `issues: write`를 deploy job으로 좁히기(템플릿 개선 후보) / ci.yml·deploy.yml 파서 사본 두 개(`::group::` 출력만 다름) / Gradle 캐시가 restore-keys로 커질 수 있음 / CLAUDE.md 구조 지도에 `.env.example`·`.mcp.json`·`.claude/` 없음 / `@SuppressWarnings("unused")`가 PMD 규칙을 실제로 끄는지 확인하지 않음

## 회귀 기준선
- `scripts/backend.sh ./gradlew check` (B1 health UP 상태만, B2 다른 Actuator 404, B3 DB 정지 시 DOWN 503, B4 계정 권한 4개, B5 시험 Postgres 태그 = compose 태그) — 12개
- `scripts/frontend.sh npm run check` (F1 빈 화면·서버 호출 없음) — 2개
- `docker compose up -d --build` 뒤 `scripts/smoke.sh` (S1~S8, S6은 db를 멈췄다 띄움) — 통과 확인 20개
