# HANDOFF: webapp-infra

> 하위 이슈가 끝날 때마다 짧게 갱신한다. 다음 세션은 이 파일과 TODO.md부터 읽는다.
> 앞 기능은 대화 기억이 아니라 실제 코드와 이 메모로 안다.

## 끝낸 것
- #2 백엔드 뼈대(Spring Boot 4.2.0, Actuator health 상태만, Flyway 0개, Testcontainers 시험 B1~B4, Docker 래퍼) — 브랜치 `2-backend-skeleton`, 커밋 b6317d0·165b6b9, PR 아직 없음(브랜치를 이어 쓸지 h-finish 때 정한다)

## 실제로 실행한 검사와 결과
| 명령 | 결과 | 날짜 |
| --- | --- | --- |
| `scripts/backend.sh ./gradlew check` (구현 전) | 실패 9/9 — Red 확인(초기화 스크립트 없음) | 2026-12-04 |
| `scripts/backend.sh ./gradlew check` | 실패 7/10 — `hikari.connection-timeout: 5s` 형식 오류(밀리초 숫자만 받음) | 2026-12-04 |
| `scripts/backend.sh ./gradlew check` | 실패 2/10 — health 응답에 `groups`(probe) 포함 → `probes.enabled: false` | 2026-12-04 |
| `scripts/backend.sh ./gradlew check --rerun-tasks` | 통과 10/10 + Spotless·Checkstyle·PMD | 2026-12-04, 12-05(스크립트 변수 이름 변경 뒤) |
| `sha256sum gradle-wrapper.jar` vs 공식 `gradle-9.9.3-wrapper.jar.sha256` | 일치 `621008af…3cdaf8` | 2026-12-05 |

## 실패와 원인
- 환경 확인: WSL 안의 Docker Engine 27.4(Docker Desktop 아님), Compose v2.32, 소켓 gid 999, buildx 플러그인 없음(legacy builder 경고 → 래퍼가 빌드 출력을 실패 때만 보여 줌).
- S0 통과: Testcontainers 소켓 공유 + `host-gateway` + `TESTCONTAINERS_HOST_OVERRIDE`가 이 WSL에서 동작한다(대안 B 불필요).
- 설계와 다르게 한 것: 시험 DB 초기화 스크립트를 bind 대신 `withCopyFileToContainer`로 복사(DooD 경로 문제 없음). Spring Boot는 4.0.x가 아니라 최신 4.2.0.
- pre-commit 문제 두 가지(아래 회고 후보 3·4). jar 하나만 사용자 승인을 받아 `--no-verify`로 커밋했다.

## 하네스 회고 후보 (h-retro가 claude 레포에 올린다)
1. h-design 스킬은 설계 단계에서 `.env.example`을 만들라고 하지만 gate_write 훅이 승인 전 쓰기를 막는다(스킬과 훅 불일치). → TODO 3으로 미룸.
2. `templates/db-readonly-init.sh`의 `ALTER DEFAULT PRIVILEGES`에 `FOR ROLE`이 없어, 앱 계정이 만든 테이블을 dbhub_ro가 읽지 못한다. 이 앱 스크립트에서는 `FOR ROLE app`으로 고쳤다(B4가 확인). 템플릿은 그대로 둠.
3. `templates/pre-commit`이 스테이징된 파일을 모두 UTF-8 텍스트로 읽어 바이너리(gradle-wrapper.jar)에서 `UnicodeDecodeError`로 멈춘다. 바이너리를 건너뛰어야 한다.
4. `templates/pre-commit`의 "값이 들어간 비밀번호" 정규식이 psql 변수 참조(`PASSWORD :'<8자 이상 변수 이름>'`)를 값으로 오인한다. 템플릿 `db-readonly-init.sh` 자체도 그대로 복사하면 걸린다. 이 앱에서는 변수 이름을 `app_pw`·`ro_pw`로 줄였다.
5. `check_filelist.py`가 `entry.lstrip("./")`로 경로를 다듬어 점으로 시작하는 파일(`.gitignore`, `.github/...`, `.env.example` 등)이 목록에 있어도 "목록 밖"으로 알린다(`lstrip`은 글자 묶음을 지움). `removeprefix("./")`가 맞다.
6. gate_write 훅이 `.claude/hooks/` 문자열이 든 읽기 전용 명령(grep)도 "고칠 수 없다"로 막는다.
7. `.harness/commands.md`의 `## 커밋 전 검사` 절은 pre-commit이 모두 실행하므로 파일을 고치는 명령(spotlessApply 등)을 넣으면 안 된다. h-implement 5절에 한 줄 안내가 있으면 좋다.

## 남은 일
- #3 프론트엔드 뼈대(TODO 2, 선행 없음, AFK)
- #4 compose로 세 층 잇기(TODO 3, 선행 #2·#3, HITL: `.env` 작성·세션 재시작)
- #5 CI·Dependabot·문서(TODO 4, 선행 #2·#3, HITL: 보안 설정) — Gradle wrapper 검증 단계 포함

## 회귀 기준선
- `scripts/backend.sh ./gradlew check` (B1 health UP 상태만, B2 다른 Actuator 404, B3 DB 정지 시 DOWN 503, B4 계정 권한)
