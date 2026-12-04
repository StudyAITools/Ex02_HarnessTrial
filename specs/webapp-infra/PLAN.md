# PLAN: Ex02_HarnessTrial 빈 웹앱 (/infra)

> 기술 조건 목록. 기획 인터뷰의 답으로 채운다. 모르는 항목은 기본값을 쓰고 "가정함"으로 표시한다.

## 만들 앱
화면(React)·API(Spring Boot)·DB(PostgreSQL)가 서로 연결만 된 빈 웹앱. 업무 테이블과 화면 내용은 없고, 기능은 이후 /feature로 정한다.

## 용도
개인 실험 — 공통 하네스 전체 시험 운전(M7)용 (README로 확인)

## 사용자 흐름
1. 사용자가 브라우저로 사이트를 열면 빈 화면이 나온다.
2. 백엔드 상태 확인 주소(`http://localhost/api/actuator/health`)를 열면 `UP`이 나온다.

## 완료 기준
- [ ] 로컬 compose로 Nginx(React 정적 파일)·Spring Boot·PostgreSQL이 함께 뜬다.
- [ ] 브라우저로 `http://localhost/`를 열면 React 빈 화면이 나온다.
- [ ] `http://localhost/api/actuator/health`가 Nginx 프록시를 거쳐 Spring Boot Actuator health에 닿고, DB가 연결되어 있으면 `{"status":"UP"}`을 돌려준다.
- [ ] health 상태에 DB 검사가 포함되어, DB를 멈추면 `DOWN`(HTTP 503)으로 바뀐다. 즉 상태값 하나로 DB 연결까지 판단된다.
- [ ] health 응답에 세부 내용(components·details)이 밖으로 보이지 않는다(상태만).
- [ ] health 말고 다른 Actuator 엔드포인트는 Nginx로도 백엔드에서도 공개되지 않는다.
- [ ] Flyway 마이그레이션이 0개일 때도 앱이 오류 없이 뜨고 health가 `UP`이다(설계에서 확인 방법을 정한다).

## 기술 조건

| 항목 | 결정 | 비고 (비교표·가정함·확인 날짜) |
| --- | --- | --- |
| 백엔드 언어·프레임워크 | Java + Spring Boot + Spring Data JPA, Gradle(Kotlin DSL) | 3-0에서 결정 |
| 프론트엔드 | React + TypeScript, Vite 빌드, Nginx로 정적 서빙 | 3-0에서 결정 |
| DB | PostgreSQL | 3-0에서 결정. DBHub 연결은 설계에서 정한다 |
| DB 스키마 관리 | Flyway 마이그레이션 + JPA `ddl-auto=validate`. 이번에는 설정만 넣고 마이그레이션 파일은 만들지 않는다 | Flyway 기록 테이블은 생겨도 된다. Flyway는 앱 DB 계정으로 돌고, DBHub 읽기 전용 계정과 분리한다 |
| 로컬 실행 환경 | 호스트에 JDK를 설치하지 않고 빌드·시험·실행을 Docker 안에서 한다 | 3-0에서 사용자 요구 |
| 배포처 | 없음 (로컬 compose) | `deploy_profile: local` |
| 배포 프로필 | local | 실제 서버에 올릴 때 h-finish "배포 프로필 바꾸기"로 external 전환 |
| CI/CD | CI: GitHub Actions(기존 `ci.yml`)가 로컬과 똑같이 Docker 안에서 `.harness/commands.md` 명령을 돌린다. setup-java·setup-node 단계는 넣지 않는다. CD: 없음 | `deploy.yml`은 local 프로필이라 시험만 돈다. 의존성 캐시는 설계에서 정한다 |

## 검사 도구 세트
| 종류 | 도구 |
| --- | --- |
| 포맷 | Java: Spotless(google-java-format) / TS: Prettier |
| 린트 | Java: Checkstyle / TS: ESLint |
| 타입 검사 | Java: `gradle compileJava` / TS: `tsc --noEmit` (설계에서 같은 검사인 `tsc -b` + tsconfig `noEmit`으로 구체화: Vite식 references 구조에서는 `tsc --noEmit`이 검사할 파일을 찾지 못한다) |
| 시험 | Java: JUnit 5 + Spring Boot Test + Testcontainers(PostgreSQL) / TS: Vitest + React Testing Library |
| 안 쓰는 코드 | TS: ESLint 안 쓰는 변수 규칙(`@typescript-eslint/no-unused-vars`) + tsconfig `noUnusedLocals`·`noUnusedParameters` / Java: Checkstyle `UnusedImports` + 안 쓰는 private 메서드·필드·지역 변수를 잡는 규칙(PMD 등, 설계에서 고른다) |
| 중복 코드 | 이번에는 넣지 않는다. 코드가 늘면 그때 붙인다(예: PMD CPD) |
| 의존성 최신 | GitHub Dependabot 버전 업데이트(gradle·npm·docker·github-actions) |
| 취약점 | GitHub Dependabot 보안 알림·보안 업데이트 |

Dependabot 운영 조건:
- 업데이트 주기는 주 1회로 한다.
- 생태계별로 PR을 묶는다(groups).
- 생태계별로 열린 PR 수에 상한을 둔다(`open-pull-requests-limit`). 숫자는 설계에서 정한다.
- 자동 병합은 켜지 않는다. Dependabot PR도 병합 전에 CI와 리뷰를 거치고, main 병합은 하네스 규칙대로 사람 승인 뒤에만 한다.

## 설계로 넘길 메모
- JDK 없이 Docker 안에서 빌드·시험할 때 Testcontainers가 Postgres 컨테이너를 어떻게 띄우는지 DESIGN.md에 적는다. 로컬과 CI(CI도 Docker 안에서 commands.md 명령을 돌린다) 각각을 다루고, 대안(compose의 Postgres + 시험 프로필 등)과 함께 비교표로 쓴다. Context7로 문서를 확인한 뒤 쓴다.
- Java의 안 쓰는 private 메서드·필드·지역 변수 검사 도구를 고른다(PMD `UnusedPrivateMethod`·`UnusedPrivateField`·`UnusedLocalVariable` 등 후보 비교, Context7 확인). commands.md 린트 명령에 넣는다.
- Gradle·npm 의존성을 매번 새로 받지 않게 하는 캐시 방법을 로컬(Docker 볼륨 등)과 CI(Actions 캐시 등)로 나누어 DESIGN.md에 적는다.
- DBHub(PostgreSQL, 읽기 전용 계정)를 설계에서 정하고 구현 때 `.mcp.json`에 추가한다(D143). DB 계정은 앱 계정(Flyway·JPA)과 DBHub 읽기 전용 계정으로 나눈다.
- 마이그레이션 0개 상태에서 Flyway가 오류 없이 지나가는지 Context7로 확인하고, 기동 점검으로 검증할 방법을 적는다.

## 선택지 비교
<!-- 배포처·DB 등 선택지가 있던 항목마다: 대안 2~3개, 월 예상 비용, 장단점, 확장성, 무료 제한·약관 주의, 추천, 확인 날짜 -->
- 배포처: `deploy_profile: local`이라 외부 플랫폼 비교를 하지 않았다. external로 바꿀 때 비교표를 쓴다.
- DB: 사용자가 PostgreSQL을 직접 정했다(로컬 compose 컨테이너, 비용 없음). 호스팅 DB 비교는 external 전환 때 한다.
- 상태 확인: Actuator health(채택) / 직접 만든 `/api/health` / 백엔드 포트 직접 노출 — Actuator가 DB 검사를 기본으로 하고, Nginx 같은 출처라 CORS가 필요 없다.
- CI 실행 방식: Docker 안에서 commands.md 명령(채택) / setup-java·setup-node 직접 실행 — 후자가 빠르지만 로컬·CI 명령이 갈라져 D47을 어긴다.
- 의존성 점검: Dependabot(채택) / CI에 Trivy·OWASP Dependency-Check — 후자는 더 엄격하지만 CI 시간이 늘어난다.
- 스키마 관리: Flyway + `ddl-auto=validate`(채택) / Liquibase / `ddl-auto=update` — 마지막은 변경 이력이 없고 운영 위험이 있다.

## 범위 밖
- 업무 테이블·API·화면 내용 (이후 /feature)
- 로그인·인증
- HTTPS·도메인
- 외부 플랫폼 배포 (deploy_profile local)
- 모니터링·로그 수집
- 중복 코드 검사 (코드가 늘면 붙인다)

## 가정함
- 호스트에 Docker Engine과 Docker Compose v2가 있다(WSL2). plan 단계에서는 Bash 실행이 막혀 확인하지 못했다. 구현 때 기동 점검에서 확인한다.
- 로컬에서 Nginx는 호스트 포트 80으로 연다. 80이 이미 쓰이고 있으면 설계·구현에서 다른 포트(예: 8081)로 바꾼다. 백엔드(8080)는 호스트에 열지 않고 compose 내부망으로만 잇는다. PostgreSQL은 DBHub(호스트 npx) 접속을 위해 `127.0.0.1`에만 연다(설계에서 결정).
- 비밀값(DB 계정·비밀번호)은 로컬 `.env`에 두고 `.env.example`에는 이름만 적는다(INTENT 지킬 것).
- 3-0에서 만든 언어 규칙 파일(`.claude/rules/java/`, `.claude/rules/typescript/`)에 안 쓰는 코드 검사를 반영하는 수정은 설계의 `## 만들 파일`에 넣는다.
