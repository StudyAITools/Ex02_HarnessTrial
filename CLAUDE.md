# CLAUDE.md — Ex02_HarnessTrial 빈 웹앱

이 레포는 StudyAITools 공통 하네스를 쓰는 앱 레포다. 하네스 원본은 claude 레포(StudyAITools/ClaudeStudy)에 있다.

## 소통

- 응답은 한국어로 한다.
- 코드의 식별자는 영어로, 주석과 문서는 한국어로, 커밋 메시지는 영어로 쓴다.
- 확인하지 못한 것은 확인하지 못했다고 말한다. 시험이 실패하면 결과를 그대로 보고한다.

## 작업 방식

- 코드·설정을 바꾸는 일은 `/infra`(빈 앱), `/feature`(기능), `/tweak`(작은 변경) 중 하나로 시작한다. 커맨드 없이 요청하면 h-router가 단계를 정한다.
- 사람 승인은 두 번이다: 설계 승인과 운영 배포 승인. 승인은 사람이 직접 `/approve`를 입력할 때만 기록된다.
- 진행 상태는 `.harness/state.json`에 있다. 다음 세션은 `specs/<이름>/HANDOFF.md`와 `TODO.md`부터 읽는다.

## 구조 지도

```
backend/                Spring Boot 4 + JPA + Flyway (Java 21, Gradle Kotlin DSL)
  Dockerfile            toolchain(JDK) → build → runtime(JRE, uid 10001)
  config/checkstyle/    Checkstyle 규칙    config/pmd/  PMD 규칙(안 쓰는 코드)
  src/main/             앱 코드, application.yml(health 상태만 공개)
  src/test/             JUnit 5 + Testcontainers(PostgreSQL) 시험 B1~B4
frontend/               React 19 + TypeScript + Vite (빈 화면)
  Dockerfile            toolchain(Node) → build → runtime(nginx)
  nginx.conf            정적 파일 + /api/actuator/health만 백엔드로
  src/                  App(빈 <main>), 시험 F1(Vitest)
docker/db-init/         로컬 DB 계정 초기화(app 앱 계정, dbhub_ro 읽기 전용)
scripts/                backend.sh·frontend.sh(Docker 안 실행 래퍼), smoke.sh(기동 점검 S1~S8)
compose.yaml            web(80) → backend(비공개) → db(127.0.0.1:5432)
.github/                CI(ci.yml), 배포(deploy.yml, local 프로필이라 시험만), Dependabot
.harness/               하네스 상태·명령(commands.md)·DBHub 설정
specs/webapp-infra/     기획·설계·TODO·HANDOFF
.cache/                 Gradle·npm 캐시(git 제외)
```

## 검증 명령

빌드·시험·린트·실행 명령은 `.harness/commands.md`에 있다. 모든 검증·훅·CI가 이 파일의 명령을 쓴다.

- 호스트에 JDK·Node를 설치하지 않는다. 모든 명령이 `scripts/backend.sh`·`scripts/frontend.sh`로 Docker 안에서 돈다.
- 시험 절 제목은 `## 테스트`다. 다른 절 제목에 `테스트`·`test`를 쓰지 않고, 명령 줄에 `#` 주석을 쓰지 않는다(파서 기준).

## 규칙 파일 (`.claude/rules/`)

| 파일 | 언제 읽히나 |
| --- | --- |
| `common/coding-style.md`, `common/patterns.md`, `common/security.md`, `common/commits.md` | 항상 |
| `common/tests.md` | 시험 파일을 다룰 때 |
| `java/coding-style.md` | `.java`, `.gradle.kts` 파일을 다룰 때 |
| `java/testing.md` | `src/test/` 아래 `.java` 파일을 다룰 때 |
| `typescript/coding-style.md` | `.ts`, `.tsx` 파일을 다룰 때 |
| `typescript/testing.md` | `*.test.ts(x)` 시험 파일을 다룰 때 |

- 언어별 규칙을 새로 만들거나 고치면, 회고 때 claude 레포 `templates/rules/`로 가져올 후보로 올린다.
