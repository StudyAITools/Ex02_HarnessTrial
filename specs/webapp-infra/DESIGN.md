# DESIGN: Ex02_HarnessTrial 빈 웹앱 (/infra)

> 한 장짜리 설계. PLAN.md와 함께 설계 승인 때 보여 준다. 승인 전 reviewer가 문서 간 일치를 검사한다.
> 라이브러리 사실은 Context7로 확인했다(2026-12-04): Testcontainers 공식 문서 "Patterns for running tests inside a Docker container", Spring Boot 참조 문서(Actuator health, Flyway 속성), GitHub Docs(dependabot.yml), PMD 문서. 버전 숫자는 구현 때 최신 안정판을 확인해 고정한다.

## 연결 구조

```mermaid
flowchart LR
  user[브라우저] -->|"http://localhost:${WEB_PORT}"| web[web: Nginx<br/>React 정적 파일]
  web -->|"= /api/actuator/health 만"| api[backend: Spring Boot<br/>8080, 호스트에 안 엶]
  api -->|"앱 계정 app (JPA·Flyway)"| db[(db: PostgreSQL)]
  dbhub[DBHub MCP<br/>호스트 npx] -->|"127.0.0.1:${DB_HOST_PORT}<br/>읽기 전용 dbhub_ro"| db
```

- compose 서비스 세 개(`web`, `backend`, `db`)가 compose 기본 네트워크로 잇는다. 호스트에 여는 포트는 `web`(`${WEB_PORT:-80}`)과 DBHub용 `db`(`127.0.0.1:${DB_HOST_PORT:-5432}`, 호스트 안에서만) 둘뿐이다. `backend` 8080은 열지 않는다.
- 배포처 없음(`deploy_profile: local`).

## 핵심 결정

### 1. 상태 확인 (Actuator health)

| 층 | 설정 | 효과 |
| --- | --- | --- |
| Spring Boot | `management.endpoints.web.exposure.include=health` | 웹으로 공개되는 Actuator는 health 하나 |
| Spring Boot | `management.endpoint.health.show-details=never`, `show-components=never` | 응답이 `{"status":"UP"}`처럼 상태만. components·details 없음 |
| Spring Boot | `management.endpoint.health.probes.enabled=false` (구현 때 추가) | probe 그룹이 켜져 있으면 응답에 `"groups":["liveness","readiness"]`가 붙는다(B1이 잡음). 쿠버네티스를 쓰지 않으므로 끈다 |
| Spring Boot | `spring.datasource.hikari.connection-timeout=5000` (구현 때 추가) | DB가 멈췄을 때 health가 기본 30초를 기다리지 않고 DOWN을 돌려준다(B3·S6) |
| Spring Boot | DataSource health(기본 켜짐)를 그대로 둔다 | DB 접속 실패 시 전체 상태가 `DOWN`, HTTP 503(기본 매핑) |
| Nginx | `location = /api/actuator/health { proxy_pass http://backend:8080/actuator/health; }` | 정확히 이 주소만 백엔드로 보낸다 |
| Nginx | `location ^~ /api/ { return 404; }` | 그 밖의 `/api/*`(다른 Actuator, `/api/actuator/health/db` 같은 하위 경로 포함)는 404. 기능 API는 이후 /feature에서 이 블록을 고쳐 연다 |
| Nginx | `location / { try_files $uri /index.html; }` | React 빈 화면 |

### 2. Flyway + JPA

- 의존성: `spring-boot-starter-flyway`(Spring Boot 4 기준 이름, 구현 때 확인) + `org.flywaydb:flyway-database-postgresql`(공식 문서: PostgreSQL은 DB별 모듈이 필요).
- `spring.jpa.hibernate.ddl-auto=validate`, `spring.flyway.locations=classpath:db/migration`(기본값).
- 마이그레이션 파일은 만들지 않는다. `spring.flyway.fail-on-missing-locations`의 기본값이 `false`라서 위치 폴더가 없어도 실패하지 않는다(공식 속성표). 실제로 오류 없이 뜨고 health가 `UP`인지는 시험 B1과 기동 점검 S2로 확인한다. Flyway 기록 테이블은 생겨도 되고 안 생겨도 된다(검사하지 않음).
- Flyway와 JPA는 같은 `spring.datasource`(앱 계정 `app`)를 쓴다. 따로 `spring.flyway.user`를 두지 않는다.

### 3. DB 계정 분리

| 계정 | 만드는 곳 | 권한 | 쓰는 곳 |
| --- | --- | --- | --- |
| `postgres`(관리자) | postgres 이미지 기본 (`POSTGRES_PASSWORD`로 이미지가 비밀번호 설정) | 슈퍼유저 | 이미지 초기화와 초기화 스크립트 실행에만. 앱은 쓰지 않는다 |
| `app` | `docker/db-init/01-app-user.sh` | 로그인, DB `app`의 소유자, 슈퍼유저 아님 | Spring Boot(JPA·Flyway) |
| `dbhub_ro` | `docker/db-init/02-dbhub-readonly.sh` (하네스 `templates/db-readonly-init.sh` 복사본) | 읽기 전용(`default_transaction_read_only=on`) | DBHub |

- `01-app-user.sh`가 하는 일(`set -eu`, `: "${APP_DB_PASSWORD:?...}"`로 시작): `CREATE ROLE app LOGIN PASSWORD :'pw' NOSUPERUSER NOCREATEDB NOCREATEROLE` → `ALTER DATABASE app OWNER TO app`. postgres 이미지는 `POSTGRES_DB=app`을 관리자 소유로 만든다. PostgreSQL 15부터 public 스키마의 소유자는 "DB 소유자"(`pg_database_owner`)이므로, DB 소유자를 `app`으로 바꾸어야 `app`이 public에 Flyway 기록 테이블과 이후 테이블을 만들 수 있다.
- 스크립트 순서는 파일 이름 순서다(01 → 02). 02는 `app` 역할이 있어야 `FOR ROLE app`을 쓸 수 있다.
- 템플릿과 다른 점: 템플릿의 `ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ...`은 스크립트를 실행한 관리자가 만든 테이블에만 적용된다. 테이블은 `app`이 Flyway로 만들기 때문에 이 앱의 `docker/db-init/02-dbhub-readonly.sh`는 `ALTER DEFAULT PRIVILEGES FOR ROLE app IN SCHEMA public GRANT SELECT ON TABLES TO dbhub_ro`로 고쳐서 만든다(시험 B4가 확인). 하네스 원본 `.claude/templates/db-readonly-init.sh`는 고치지 않고 그대로 두며, 회고 때 하네스 템플릿 개선 후보로 올린다.
- 초기화 스크립트는 DB 볼륨을 처음 만들 때 한 번만 돈다. 계정을 바꾸려면 `docker compose down -v` 뒤 다시 띄운다. 이 명령은 로컬 DB 데이터를 모두 지운다는 경고와 함께 README에 적는다.
- 시험도 같은 스크립트로 계정을 만든다. 시험용 Postgres 컨테이너(Testcontainers)에 `docker/db-init/`을 `/docker-entrypoint-initdb.d`로 연결하고, 시험 전용 비밀번호를 환경 변수로 준다. 앱은 `@DynamicPropertySource`로 **`app` 계정**으로 접속한다(`@ServiceConnection`은 컨테이너의 슈퍼유저로 붙으므로 쓰지 않는다). 그래서 계정·소유권 결함을 시험 B1·B4가 잡는다.
- 시험 비밀번호는 코드에 상수로 쓰지 않는다(common/security.md). 시험이 시작할 때 `UUID.randomUUID()`로 만들어, 같은 값을 컨테이너 환경 변수(`POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `DBHUB_RO_PASSWORD`)와 `spring.datasource.password`에 넘긴다.
- (구현 때 바꿈) 초기화 스크립트는 bind 마운트가 아니라 `withCopyFileToContainer`로 컨테이너에 **복사**한다(모드 0755). 복사는 Docker API(tar)로 전달되어 호스트 경로 해석이 필요 없으므로 DooD 경로 문제가 없다. `scripts/backend.sh`의 같은 경로 연결(`-v $PWD:$PWD`)은 이후 bind를 쓰는 시험을 위해 남겨 둔다.

### 4. Docker 안에서 빌드·시험 (호스트 JDK·Node 없음)

- 각 Dockerfile의 첫 단계를 `toolchain`으로 둔다: `backend/Dockerfile`은 `FROM eclipse-temurin:21-jdk AS toolchain`, `frontend/Dockerfile`은 `FROM node:24-alpine AS toolchain`. 그다음 `build`(앱 빌드) → 실행 단계(JRE / nginx) 순서다.
- `scripts/backend.sh <명령>`·`scripts/frontend.sh <명령>`은 `docker build --target toolchain`으로 만든 이미지 안에서 명령을 실행한다. 레포를 같은 경로로 연결하고(`-v $PWD:$PWD -w $PWD/backend`), 호스트 사용자 uid·gid로 실행해 산출물이 root 소유가 되지 않게 한다. 이 uid에는 홈 폴더가 없으므로 `HOME=$PWD/.cache/home`을 지정한다. Testcontainers·Gradle·npm이 설정 파일을 그곳에 쓴다.
- 이미지 태그가 Dockerfile 한 곳에만 있다. 그래서 Dependabot이 Dockerfile을 올리면 시험 도구 이미지도 같이 올라간다.
- `scripts/frontend.sh`는 `node_modules`가 없거나 `package-lock.json`보다 오래됐으면 먼저 `npm ci`를 실행한다.

### 5. Testcontainers를 Docker 안에서 돌리기 — 로컬·CI 비교

| 방식 | 로컬(WSL2) | CI(GitHub Actions ubuntu 러너) | 장점 | 단점 |
| --- | --- | --- | --- | --- |
| **A. Testcontainers + Docker 소켓 공유(형제 컨테이너) — 채택** | `scripts/backend.sh`가 시험 컨테이너에 `/var/run/docker.sock`을 연결하고 `--group-add <소켓 gid>`로 권한을 준다. 시험이 띄운 Postgres는 호스트 Docker에 **형제 컨테이너**로 뜬다. 시험 컨테이너가 그 포트에 닿도록 `--add-host=host.docker.internal:host-gateway`와 `TESTCONTAINERS_HOST_OVERRIDE=host.docker.internal`을 준다(공식 문서: Docker Desktop은 이 설정이 필요. Linux 엔진에서는 `host-gateway`가 같은 이름을 만들어 준다) | 같은 스크립트를 그대로 쓴다. 러너에 Docker 엔진이 기본으로 있다 | 시험마다 깨끗한 실제 Postgres를 띄운다. 같은 초기화 스크립트로 계정을 만들고 `@DynamicPropertySource`로 `app` 계정에 붙어 운영과 같은 권한으로 시험한다(3절). 로컬·CI 명령이 같다 | 소켓을 연결한 컨테이너는 호스트 Docker 전체를 다룰 수 있다(로컬 개발용이라 받아들임). 주소 설정이 틀리면 연결 시간 초과가 난다 → 기동 점검 S0에서 먼저 확인 |
| B. compose의 시험용 Postgres + `test` 프로필 | `docker compose -f compose.test.yaml run --rm backend-test ./gradlew test`. Postgres 서비스가 healthy가 되면 시험을 시작한다. 같은 compose 네트워크라 주소가 `db-test:5432`로 단순하다 | 같은 명령 | 소켓 연결이 필요 없다. 네트워크가 단순하다 | 시험끼리 DB를 함께 쓴다(시험마다 데이터를 지워야 함). DB 정지 시험(B3)을 시험 코드 안에서 할 수 없다. compose 파일이 하나 더 생긴다 |
| C. Docker-in-Docker(`docker:dind`, privileged) | 시험 컨테이너 안에 Docker 엔진을 따로 띄운다 | 같은 방식 | 호스트 Docker와 완전히 분리된다 | privileged가 필요하고 느리다. 캐시가 매번 비어 이미지를 다시 받는다. 가장 복잡하다 |

- 추천은 A다. 공식 문서가 "Docker wormhole" 패턴으로 안내하는 방식이고, 로컬과 CI가 같은 명령을 쓴다(D47).
- CI에서도 소켓을 연결해도 되는 근거: GitHub 호스트 러너는 작업이 끝나면 버려지는 일회용 VM이다. `ci.yml`은 비밀값을 쓰지 않고 권한도 `contents: read`뿐이다. 또 포크에서 온 PR의 `pull_request` 실행은 GitHub이 읽기 전용 토큰으로 돌린다. 그래서 시험 코드가 러너의 Docker를 다룰 수 있어도 레포·비밀값으로 번지지 않는다.
- **A가 막힐 때의 대안은 B다.** 기동 점검 S0이 WSL 환경에서 반복해서 실패하면(예: Docker Desktop 소켓 경로나 권한 문제) 사람에게 알리고 B로 바꾼다. 이 경우 설계 변경으로 기록한다.
- 확인하지 못한 것: 이 PC의 Docker가 Docker Desktop인지 WSL 안의 엔진인지(plan 단계에서 Bash가 막힘). 두 경우 모두 위 설정으로 동작하도록 골랐지만, 실제 동작은 S0에서 확인한다.

### 6. 의존성 캐시 — 로컬·CI

| 대상 | 로컬 | CI |
| --- | --- | --- |
| Gradle 배포판·의존성 | `GRADLE_USER_HOME=$PWD/.cache/gradle`(레포 안, git 제외)로 지정해 컨테이너가 바뀌어도 남는다 | `actions/cache`(SHA 고정)로 `.cache/gradle/caches`와 `.cache/gradle/wrapper`를 복원·저장한다(daemon 로그 등 나머지는 빼서 캐시를 줄인다. 구현 때 바꿈). 키는 `gradle/libs.versions.toml`, `**/*.gradle.kts`, `gradle-wrapper.properties`의 해시 |
| npm 패키지 | `npm_config_cache=$PWD/.cache/npm`. `frontend/node_modules`는 레포 폴더에 그대로 남는다(git 제외) | `actions/cache`로 `.cache/npm`을 복원한다. 키는 `frontend/package-lock.json`의 해시. `node_modules`는 캐시하지 않고 `npm ci`로 새로 만든다 |
| 홈 폴더(`HOME`) | `.cache/home` | 캐시하지 않는다 |
| 시험 도구 이미지(toolchain 단계) | 로컬 Docker 빌드 캐시 | 매번 기본 이미지를 받는다(몇십 초). 느려지면 그때 buildx `type=gha` 캐시를 붙인다(지금은 넣지 않음) |
| Testcontainers Postgres 이미지 | 로컬 Docker에 남는다 | 매번 받는다(작은 alpine 이미지) |

- 캐시를 Docker 이름 볼륨이 아니라 레포 안 `.cache/`(bind)에 두는 이유: CI의 `actions/cache`가 그 경로를 그대로 저장할 수 있어서 로컬과 CI가 같은 스크립트를 쓴다.

### 7. 검사 도구

| 종류 | 백엔드 | 프론트엔드 |
| --- | --- | --- |
| 포맷 | Spotless + google-java-format (`spotlessCheck`, 고칠 때 `spotlessApply`) | Prettier (`format:check`) |
| 린트 | Checkstyle(`UnusedImports` 포함, `config/checkstyle/checkstyle.xml`) | ESLint flat config + typescript-eslint (`@typescript-eslint/no-unused-vars`: error) + react-hooks |
| 안 쓰는 코드 | **PMD**(Gradle 내장 `pmd` 플러그인) 규칙 파일 `config/pmd/ruleset.xml`에 `category/java/bestpractices.xml`의 `UnusedPrivateMethod`·`UnusedPrivateField`·`UnusedLocalVariable`·`UnusedFormalParameter`만 넣는다. 이유: Checkstyle에는 안 쓰는 private 메서드·필드 규칙이 없다. PMD는 Gradle 내장이라 플러그인을 더 받지 않는다. 일부러 남길 때는 `@SuppressWarnings("unused")`와 이유 주석을 쓴다 | `tsconfig`의 `noUnusedLocals`·`noUnusedParameters`: true + 위 ESLint 규칙 |
| 타입 검사 | `compileJava compileTestJava` | `tsc -b` (`typecheck`). Vite식 `tsconfig.json`은 `files: []` + `references`만 가진 묶음이라 `tsc --noEmit`을 그대로 쓰면 검사할 파일이 없어 그냥 통과한다. 그래서 references를 따라가는 `tsc -b`를 쓰고, `tsconfig.app.json`(src)과 `tsconfig.node.json`(vite.config.ts) 둘 다에 `noEmit: true`, `strict`, `noUnusedLocals`, `noUnusedParameters`를 넣는다. PLAN의 "tsc --noEmit"과 같은 검사(출력 없이 타입만)이다 |
| 시험 | JUnit 5 + Spring Boot Test + Testcontainers(PostgreSQL 모듈, JUnit 5 연동) | Vitest + React Testing Library (jsdom) |
| 묶음 | `./gradlew check` = spotlessCheck + checkstyle + pmd + test | `npm run check` = typecheck + lint + format:check + test |
| 의존성·취약점 | Dependabot (아래 8) | Dependabot |

### 8. Dependabot (`.github/dependabot.yml`)

| package-ecosystem | directory | 묶음(groups) | 열린 PR 상한 |
| --- | --- | --- | --- |
| `gradle` | `/backend` | `gradle-all`: `patterns: ["*"]` | 3 |
| `npm` | `/frontend` | `npm-all`: `patterns: ["*"]` | 3 |
| `docker` | `/backend`, `/frontend` (`directories`) | `docker-all`: `patterns: ["*"]` | 2 |
| `github-actions` | `/` | `actions-all`: `patterns: ["*"]` | 2 |
| `docker-compose` | `/` (`compose.yaml`) | `compose-all`: `patterns: ["*"]` | 1 |

- 모든 항목에 `schedule: {interval: weekly, day: monday, time: "09:00", timezone: "Asia/Seoul"}`을 쓴다.
- 자동 병합은 켜지 않는다(auto-merge 워크플로를 만들지 않는다). Dependabot PR도 `ci.yml`(pull_request)을 거치고, 하네스 리뷰와 사람 `/approve` 뒤에만 main에 병합한다.
- **취약점(보안 알림·보안 업데이트)**: `dependabot.yml`이 아니라 레포 설정에서 켠다. 켜는 곳은 Settings → Code security → "Dependabot alerts"와 "Dependabot security updates"다. 또는 레포 관리자가 `gh api -X PUT repos/StudyAITools/Ex02_HarnessTrial/vulnerability-alerts`와 `gh api -X PUT repos/StudyAITools/Ex02_HarnessTrial/automated-security-fixes`를 실행한다. 레포 설정을 바꾸는 일이라 TODO 4에서 사람 확인을 받은 뒤 한다. 보안 업데이트 PR에도 자동 병합은 없고 같은 CI·리뷰·승인을 거친다.
- compose 이미지(구현 때 바꿈, 사용자 결정 2026-12-05): Dependabot에는 `docker-compose` 생태계가 따로 있다(GitHub 문서 확인). 그래서 위 표에 넣어 compose.yaml의 `postgres` 태그도 PR이 오게 한다. 시험 상수 `TestDatabase.IMAGE`는 Dependabot이 고치지 않으므로, 두 태그가 다르면 실패하는 시험 B5를 둔다. README에 "Postgres 버전은 compose.yaml과 시험 상수 두 곳"이라고 적는다.

### 9. CI (`.github/workflows/ci.yml`, `deploy.yml` test job)

- 언어 준비 단계(setup-java·setup-node)는 넣지 않는다. `actions/cache` 두 개(Gradle, npm)를 넣은 뒤 기존처럼 `.harness/commands.md`의 테스트 명령을 실행한다.
- **파서 기준**: `ci.yml`·`deploy.yml`과 하네스 훅(`record_test.py`)은 commands.md에서 제목 줄(`#`)에 `테스트` 또는 `test`가 든 절의 코드만 시험 명령으로 읽는다. 그래서 commands.md의 시험 절 제목은 **`## 테스트`**로 하고, 다른 절 제목에는 이 두 낱말을 쓰지 않는다.
- 이 파서는 `#`으로 시작하는 줄을 모두 제목으로 본다. 코드 블록 안의 셸 주석(`# ...`)도 제목으로 잡혀 절이 끊긴다. 그래서 commands.md의 코드 블록과 명령 줄에는 `#` 주석을 쓰지 않는다.
- `## 테스트` 절의 명령은 `scripts/backend.sh ./gradlew check`와 `scripts/frontend.sh npm run check` 두 줄이다. 그래서 CI에서 포맷·린트·안 쓰는 코드·타입·시험이 모두 돈다.
- Gradle wrapper 검증: `ci.yml`·`deploy.yml`의 시험 단계 앞에 `gradle/actions/wrapper-validation`(SHA 고정)을 넣어 `backend/gradle/wrapper/gradle-wrapper.jar`가 Gradle 공식 체크섬과 맞는지 확인한다. 처음 커밋한 jar는 2026-12-05에 `gradle-9.9.3-wrapper.jar.sha256`과 손으로 대조했다(일치).
- `deploy.yml`의 test job에는 "명령이 없으면 실패" 검사가 없어서, 명령을 읽지 못하면 조용히 통과한다. `ci.yml`과 같은 검사를 넣는다.
- 러너 사용자의 uid·gid로 컨테이너를 실행하므로 캐시 경로 권한이 맞는다.

### 10. compose (`compose.yaml`)

| 서비스 | 이미지·빌드 | environment | healthcheck | depends_on | 포트 |
| --- | --- | --- | --- | --- | --- |
| `db` | `postgres:17-alpine`(태그 고정) | `POSTGRES_DB=app`, `POSTGRES_PASSWORD=${POSTGRES_PASSWORD:?}`, `APP_DB_PASSWORD=${APP_DB_PASSWORD:?}`, `DBHUB_RO_PASSWORD=${DBHUB_RO_PASSWORD:?}` | `pg_isready -U postgres -d app` (5초 간격) | — | `127.0.0.1:${DB_HOST_PORT:-5432}:5432` |
| `backend` | `backend/Dockerfile` 실행 단계 | `SPRING_DATASOURCE_URL=jdbc:postgresql://db:5432/app`, `SPRING_DATASOURCE_USERNAME=app`, `SPRING_DATASOURCE_PASSWORD=${APP_DB_PASSWORD:?}` | 없음(이미지에 curl이 없다. 상태는 web을 거쳐 S4로 본다) | `db: condition: service_healthy` | 열지 않음 |
| `web` | `frontend/Dockerfile` 실행 단계(nginx) | — | — | `backend: condition: service_started` | `${WEB_PORT:-80}:80` |

- 볼륨: `db-data`(이름 볼륨, `/var/lib/postgresql/data`), `./docker/db-init:/docker-entrypoint-initdb.d:ro`.
- nginx는 기동할 때 `proxy_pass`의 `backend` 이름을 해석한다. 그래서 web은 backend 컨테이너가 시작된 뒤에 뜬다.
- backend가 DB 재시작 뒤 다시 붙는 것은 Hikari 연결 풀이 처리한다(S6에서 확인).

### 11. 그 밖의 파일 내용

- `.gitignore`에 더할 것: `.cache/`(Gradle·npm 캐시와 `HOME` 전부), `backend/build/`, `backend/.gradle/`, `frontend/node_modules/`, `frontend/dist/`. `.env`는 이미 있다. 확인: 빌드·시험을 돌린 뒤 `git status --porcelain --ignored`에서 `.cache/`가 무시됨(`!!`)으로만 나오고 `git ls-files .cache`가 비어 있다(TODO 1 완료 조건).
- `.mcp.json`: 템플릿 `mcp-servers.json`의 `dbhub` 항목을 그대로 옮긴다(`npx -y @bytebase/dbhub@2.1.0 --transport stdio --config .harness/dbhub.toml`). DSN 값은 넣지 않는다. 접속 주소는 `.env`의 `DBHUB_DSN`에만 있다(INTENT "비밀값을 커밋하지 않는다"). config `mcp_enabled`에 `dbhub`를 더한다.
- `.harness/dbhub.toml`: 템플릿 그대로(lazy, readonly, max_rows 100).
- INTENT "호스트에 JDK·Node 없이"의 예외: DBHub MCP는 앱의 빌드·시험·실행이 아니라 Claude Code의 개발 도구다. 하네스 표준(D143)대로 호스트의 `npx`로 띄운다. 호스트에 Node가 없으면 DBHub만 켜지지 않고 앱 빌드·시험·실행에는 영향이 없다. 이 예외를 README에 적는다.

## 프로젝트 구조

```
.
├── backend/                     Spring Boot 앱 (Gradle Kotlin DSL)
│   ├── Dockerfile               toolchain → build → runtime(JRE)
│   ├── build.gradle.kts, settings.gradle.kts, gradlew, gradle/
│   ├── config/checkstyle/       Checkstyle 규칙
│   ├── config/pmd/              PMD 규칙(안 쓰는 코드)
│   └── src/main|test/           앱·시험 코드
├── frontend/                    React + TypeScript (Vite)
│   ├── Dockerfile               toolchain → build → runtime(nginx)
│   ├── nginx.conf               정적 파일 + /api/actuator/health 프록시
│   └── src/                     App(빈 화면)·시험
├── docker/db-init/              로컬 DB 계정 초기화(app, dbhub_ro)
├── scripts/                     Docker 안 실행 래퍼, 기동 점검
├── compose.yaml                 web·backend·db
├── .github/                     CI, Dependabot
└── .harness/                    하네스 상태·명령·DBHub 설정
```

## 만들 파일
<!-- 한 줄에 경로 하나. 폴더는 `/`로 끝낸다. 목록 밖 파일을 바꾸면 훅이 알린다 -->
backend/Dockerfile
backend/.dockerignore
backend/build.gradle.kts
backend/settings.gradle.kts
backend/gradlew
backend/gradlew.bat
backend/gradle/
backend/config/checkstyle/checkstyle.xml
backend/config/pmd/ruleset.xml
backend/src/main/java/
backend/src/main/resources/application.yml
backend/src/test/java/
frontend/Dockerfile
frontend/.dockerignore
frontend/nginx.conf
frontend/package.json
frontend/package-lock.json
frontend/tsconfig.json
frontend/tsconfig.app.json
frontend/tsconfig.node.json
frontend/vite.config.ts
frontend/eslint.config.js
frontend/.prettierrc.json
frontend/.prettierignore
frontend/index.html
frontend/src/
docker/db-init/01-app-user.sh
docker/db-init/02-dbhub-readonly.sh
scripts/backend.sh
scripts/frontend.sh
scripts/smoke.sh
compose.yaml
.env.example
.gitignore
.mcp.json
.harness/commands.md
.harness/dbhub.toml
.harness/config.json
.github/workflows/ci.yml
.github/workflows/deploy.yml
.github/dependabot.yml
.claude/rules/java/coding-style.md
.claude/rules/typescript/coding-style.md
CLAUDE.md
README.md

## 가드레일 명령
<!-- /infra가 끝나면 .harness/commands.md에 그대로 옮긴다. 모두 레포 루트에서 실행한다 -->
| 종류 | 명령 |
| --- | --- |
| 빌드 | `scripts/backend.sh ./gradlew bootJar` · `scripts/frontend.sh npm run build` · 이미지: `docker compose build` |
| 타입 검사 | `scripts/backend.sh ./gradlew compileJava compileTestJava` · `scripts/frontend.sh npm run typecheck` |
| 린트·포맷 | `scripts/backend.sh ./gradlew spotlessCheck checkstyleMain checkstyleTest pmdMain pmdTest` · `scripts/frontend.sh npm run lint` · `scripts/frontend.sh npm run format:check` (고치기: `spotlessApply`, `npm run format`) |
| 시험 (commands.md 제목 `## 테스트`, CI가 돌리는 절) | `scripts/backend.sh ./gradlew check` · `scripts/frontend.sh npm run check` |
| 실행 | `docker compose up -d --build` → 기동 점검 `scripts/smoke.sh` · 끄기 `docker compose down` |

## 환경 변수·API 키·시크릿
<!-- 이 표로 .env.example(이름만)을 만든다. 운영은 연결하지 않았다(deploy_profile local) -->
| 이름 | 용도 | 로컬 값 위치 | 운영 값 위치 | 상태 |
| --- | --- | --- | --- | --- |
| `POSTGRES_PASSWORD` | DB 관리자(`postgres`) 비밀번호. 이미지가 관리자 비밀번호로 설정하고, 초기화 스크립트 실행에만 쓴다. 앱은 쓰지 않는다 | `.env` | 미연결 | 사람이 넣음 |
| `APP_DB_PASSWORD` | 앱 계정 `app` 비밀번호(JPA·Flyway). compose가 `SPRING_DATASOURCE_PASSWORD`로 넘긴다 | `.env` | 미연결 | 사람이 넣음 |
| `DBHUB_RO_PASSWORD` | DBHub 읽기 전용 계정 `dbhub_ro` 비밀번호 | `.env`만 | 운영 없음 | 사람이 넣음 |
| `DBHUB_DSN` | DBHub 접속 문자열 `postgres://dbhub_ro:<DBHUB_RO_PASSWORD와 같은 값>@127.0.0.1:<DB_HOST_PORT>/app?sslmode=disable` | `.env`만 | 운영 없음 | 사람이 넣음 |
| `WEB_PORT` | Nginx 호스트 포트(비밀값 아님, 기본 80) | `.env`(선택) | 미연결 | 기본값 있음 |
| `DB_HOST_PORT` | DBHub용 DB 호스트 포트(비밀값 아님, 기본 5432, 127.0.0.1에만 열림) | `.env`(선택) | 미연결 | 기본값 있음 |

- 사용자 이름(`app`, `dbhub_ro`)과 DB 이름(`app`)은 비밀값이 아니라서 compose와 초기화 스크립트에 고정한다.
- 필수 값이 비어 있으면 compose가 `${APP_DB_PASSWORD:?...}` 형식으로 시작 전에 멈추고, 초기화 스크립트도 `:?`로 멈춘다(common/security.md "시작할 때 확인").
- 운영 시크릿은 없다. 그래서 `deploy.yml`의 `REQUIRED_SECRETS`는 비워 둔다.

## 시험 명세 (기동 점검 위주)

자동 시험(구현 때 실패하는 시험부터 쓴다):

- [ ] B1 `HealthEndpointTest`(백엔드, Testcontainers Postgres + `docker/db-init/` 초기화, **`app` 계정으로 접속**): 마이그레이션 0개로 앱이 뜨고 `GET /actuator/health` → 200, 본문이 정확히 `{"status":"UP"}`이다(`components`·`details` 키 없음).
- [ ] B2 `ActuatorExposureTest`: `GET /actuator/info`, `/actuator/env`, `/actuator/flyway`, `/actuator/beans` → 모두 404.
- [ ] B3 `HealthDownTest`: 시험 전용 Postgres 컨테이너를 멈춘 뒤 `GET /actuator/health` → 503, 본문 `{"status":"DOWN"}`(DB 연결이 상태에 포함됨).
- [ ] B4 `DbAccountsTest`(같은 초기화 컨테이너, JDBC 직접. 마이그레이션이 0개라 시험이 `app` 연결로 시험용 테이블 하나를 직접 만든다): `app`은 public에 테이블을 만들 수 있다. `dbhub_ro`는 `app`이 만든 그 테이블을 SELECT할 수 있지만(`FOR ROLE app` 기본 권한), `CREATE TABLE`과 `INSERT`는 SQLState `42501`(권한 부족)이나 `25006`(읽기 전용 트랜잭션)으로 거부된다. `app`은 슈퍼유저·역할 생성·DB 생성 권한이 없다(`pg_roles`).
- [ ] B5 `PostgresImageTagTest`(구현 때 더함, 사용자 결정): `TestDatabase.IMAGE`가 `compose.yaml`의 `postgres` 이미지 줄(정확히 한 줄)과 같다. Dependabot이 compose만 올리면 CI가 실패해 시험 상수를 맞추게 한다.
- [ ] F1 `App.test.tsx`: `App`을 그리면 오류가 나지 않고, 화면에 글자가 없다(빈 화면). 서버 호출을 하지 않는다.

사전 점검(TODO 1에서 한 번, smoke.sh 밖):

- [ ] S0 Testcontainers 연결: `scripts/backend.sh ./gradlew test`가 로컬 WSL에서 통과한다(A 방식 확인. 실패하면 5절의 대안 B 검토).

기동 점검(`scripts/smoke.sh`가 S1~S8을 차례로 확인한다. compose를 띄운 뒤 실행하고, 실패하면 0이 아닌 값으로 끝난다):

- [ ] S1 서버가 뜬다: `docker compose up -d --build` → 세 서비스가 running이고 `db`는 healthy.
- [ ] S2 마이그레이션 0개로 기동: `docker compose logs backend`에 Flyway 오류·애플리케이션 시작 실패가 없다.
- [ ] S3 첫 화면이 열린다: `curl -fsS http://localhost:${WEB_PORT}/` → 200, `text/html`, `<div id="root">` 포함.
- [ ] S4 상태 확인 API: `curl -s http://localhost:${WEB_PORT}/api/actuator/health` → 200, `{"status":"UP"}`만.
- [ ] S5 다른 경로 차단: `/api/actuator/info`, `/api/actuator/env`, `/api/actuator/health/db`, `/api/anything` → 404.
- [ ] S6 DB 연결 판단: `docker compose stop db` → health 503 `{"status":"DOWN"}` → `docker compose start db` → 60초 안에 다시 `UP`.
- [ ] S7 백엔드 비공개: `docker compose ps --format json`에서 backend의 Publishers(호스트 포트)가 비어 있다. db는 `127.0.0.1`에만 열려 있다.
- [ ] S8 DBHub 계정(compose DB): `docker compose exec db psql -U dbhub_ro -d app`로 `SELECT 1`은 되고 `CREATE TABLE`은 거부된다. smoke.sh 밖 수동 확인: 세션을 다시 켠 뒤 DBHub MCP로 `SELECT 1`이 된다.
- 참고: `/api`(슬래시 없음)는 `location /`로 가서 index.html(200)이 나온다. 공개되는 Actuator가 아니므로 막지 않는다.

## 가정함
- 호스트에 Docker 엔진과 Compose v2가 있다(WSL2). Docker Desktop인지 WSL 안의 엔진인지는 확인하지 못했다(plan 단계 Bash 막힘). 5절 설정은 두 경우 모두를 노리고 S0에서 확인한다.
- Nginx 호스트 포트는 `WEB_PORT`(기본 80)다. 80이 이미 쓰이고 있으면 `.env`에서 바꾼다.
- 백엔드 8080은 호스트에 열지 않는다. DB는 DBHub 때문에 `127.0.0.1:${DB_HOST_PORT}`로만 연다. 기획의 "PostgreSQL을 호스트에 열지 않는다" 가정을 DBHub 요구에 맞게 이렇게 고쳤다.
- 버전: Java 21(LTS), Spring Boot 4.0.x, Node 24(LTS), Postgres 17. 구현 때 최신 패치를 확인해 고정한다(Gradle 버전 카탈로그, Dockerfile 태그).
- 비밀값은 로컬 `.env`에만 두고 `.env.example`에는 이름만 적는다.
- 3-0에서 만든 언어 규칙 파일에 안 쓰는 코드 검사, Docker 래퍼 명령, `tsc -b`를 반영한다(`## 만들 파일`의 `.claude/rules/...` 두 줄, 승인 창이 뜬다). config `check_tools.typescript.typecheck`도 `tsc -b`로 고친다.
- 확인하지 못한 라이브러리 사실(구현 때 Context7·실행으로 확인): Spring Boot 4의 `spring-boot-starter-flyway` 이름, Testcontainers 2.x의 PostgreSQL 모듈 이름, `host-gateway` + `TESTCONTAINERS_HOST_OVERRIDE`가 이 PC에서 동작하는지(S0), Dependabot `docker` 생태계가 compose 파일을 보는지, `docker compose ps --format json`의 호스트 포트 키 이름(`Publishers`, S7).
- 확인한 것: commands.md 파서 기준은 `ci.yml`·`deploy.yml`과 하네스 훅(`gate_write.py`의 `test_commands`, `record_test.py`가 이를 가져다 씀)에서 같다(제목 줄에 `테스트|test`).
