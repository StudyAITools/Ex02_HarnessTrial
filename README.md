# Ex02_HarnessTrial

화면(React + Nginx), API(Spring Boot + JPA), DB(PostgreSQL)가 연결만 된 빈 웹앱이다. 공통 하네스(StudyAITools/ClaudeStudy) 시험 운전(M7)용 레포다.
사이트를 열면 빈 화면이 나오고, `/api/actuator/health`가 상태(`UP`/`DOWN`)만으로 DB 연결까지 알려 준다. 기능은 이후 `/feature`로 붙인다.

## 준비물

- Docker 엔진과 Docker Compose v2. 호스트에 JDK·Node는 **설치하지 않는다**. 빌드·시험·실행이 모두 Docker 안에서 돈다.
- `curl`(기동 점검 스크립트가 쓴다).

## 실행

1. `.env.example`을 `.env`로 복사하고 값을 채운다. `.env`는 커밋하지 않는다(`.gitignore`).
   - `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `DBHUB_RO_PASSWORD`: 서로 다른 비밀번호(예: `openssl rand -hex 16`)
   - `DBHUB_DSN`: `postgres://dbhub_ro:<DBHUB_RO_PASSWORD와 같은 값>@127.0.0.1:<DB_HOST_PORT>/app?sslmode=disable`
   - `WEB_PORT`(기본 80), `DB_HOST_PORT`(기본 5432): 이미 쓰는 포트면 바꾼다.
2. 띄운다: `docker compose up -d --build`
3. 확인한다: `scripts/smoke.sh`(기동 점검 S1~S8). S6은 db를 잠깐 멈췄다가 다시 띄운다.
   - 브라우저: `http://localhost`(빈 화면), `http://localhost/api/actuator/health` → `{"status":"UP"}`
4. 끈다: `docker compose down`

> **주의: `docker compose down -v`는 DB 데이터를 지운다.** `-v`는 `db-data` 볼륨까지 지워 테이블과 데이터가 모두 사라진다.
> DB 계정 초기화 스크립트(`docker/db-init/`)는 볼륨이 비어 있을 때 한 번만 돈다. 그래서 `.env`의 비밀번호를 바꾼 뒤에는 볼륨을 지워야(`down -v`) 새 비밀번호가 적용된다.

## 시험과 검사

모든 명령은 레포 루트에서 실행하고 `.harness/commands.md`에 모여 있다. CI도 같은 명령을 돌린다.

| 할 일 | 명령 |
| --- | --- |
| 백엔드 전체(포맷·Checkstyle·PMD·시험) | `scripts/backend.sh ./gradlew check` |
| 프론트엔드 전체(타입·ESLint·Prettier·시험) | `scripts/frontend.sh npm run check` |
| 포맷 고치기 | `scripts/backend.sh ./gradlew spotlessApply` · `scripts/frontend.sh npm run format` |
| 빌드 | `scripts/backend.sh ./gradlew bootJar` · `scripts/frontend.sh npm run build` · 이미지 `docker compose build` |

- 백엔드 시험은 Testcontainers로 시험용 PostgreSQL 컨테이너를 띄운다. `scripts/backend.sh`가 Docker 소켓을 넘겨 준다.
- 의존성 캐시는 레포 안 `.cache/`(git 제외)에 쌓인다. 지워도 되고, 지우면 다음 실행 때 다시 받는다.

## 버전 맞추기

- **PostgreSQL 이미지 태그는 두 곳에 있다**: `compose.yaml`의 `db.image`와 시험 상수 `backend/src/test/java/dev/harnesstrial/TestDatabase.java`의 `IMAGE`. Dependabot(`docker-compose`)은 compose.yaml만 올리므로, 그 PR에서 시험 상수도 같은 태그로 바꾼다. 맞추지 않으면 시험 B5(`PostgresImageTagTest`)가 실패한다.
- 의존성(Gradle·npm·Dockerfile 기본 이미지·compose 이미지·GitHub Actions)은 Dependabot이 매주 월요일 생태계별로 묶어 PR을 연다(`.github/dependabot.yml`). 자동 병합은 없다. Dependabot은 기본 브랜치(main)의 설정만 읽으므로 main에 병합된 뒤부터 동작한다.
- 취약점: Dependabot 보안 알림과 보안 업데이트가 레포 설정에서 켜져 있다. 보안 업데이트 PR도 같은 CI·리뷰·승인을 거친다.

## DBHub (개발 도구)

- Claude Code가 로컬 DB를 읽기 전용으로 조회하는 MCP 서버다(`.mcp.json`, `.harness/dbhub.toml`). 접속은 `.env`의 `DBHUB_DSN`(`dbhub_ro` 계정)으로 한다.
- **"호스트에 Node 없이"의 예외**: DBHub는 앱의 빌드·시험·실행이 아니라 개발 도구라서, 하네스 표준대로 호스트의 `npx`로 띄운다. 호스트에 Node가 없으면 DBHub만 켜지지 않고 앱에는 영향이 없다.
- 새 MCP 서버라 처음 한 번 Claude Code 세션을 다시 시작해 승인해야 한다.

## 구조

폴더 구조와 역할은 `CLAUDE.md`의 "구조 지도"에 있다. 설계는 `specs/webapp-infra/DESIGN.md`에 있다.
