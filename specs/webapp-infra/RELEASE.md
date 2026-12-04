# RELEASE: webapp-infra

> 출시 체크리스트(D106). 앞 단계 결과를 모아 몇 줄로 쓰고, 운영 배포 승인(`/approve`) 때 보여 준다.
> state.json의 `release`에 이 파일 경로를 연결해야 운영 배포 승인이 기록된다(D103).

- [x] 시험 통과(통합 브랜치, 2026-12-05):
  - `scripts/backend.sh ./gradlew check --rerun-tasks`: 12/12(B1~B5), 포맷·Checkstyle·PMD 통과
  - `scripts/frontend.sh npm run check`: 2/2(F1), 타입·ESLint·Prettier 통과
  - `docker compose up -d --build` → `scripts/smoke.sh`: S1~S8 모두 통과
  - 상태 확인 `200 {"status":"UP"}`, DBHub `SELECT 1` 성공
  - Playwright: 첫 화면이 빈 `<main>`이고 콘솔 오류 0
  - PR #10 CI: push·pull_request 모두 통과
- [x] 바뀐 시험과 이유: 시험 명세의 시험은 바꾸지 않았다(`.harness/test-changes.md` 없음). 사용자 결정으로 B5(시험 Postgres 태그 = compose 태그)를 더했다.
- [x] 리뷰 필수 항목 해결:
  - 하위 PR #6·#7·#8·#9의 필수 의견은 모두 해결했다.
  - 출시 PR #10 리뷰는 필수 0개다.
  - 선택 의견은 HANDOFF "나중에 검토할 리뷰 선택 의견"에 있다.
- [x] 환경 변수·시크릿 준비:
  - 운영 시크릿 없음(`deploy_profile: local`, `REQUIRED_SECRETS` 비어 있음).
  - 로컬 `.env`는 사용자가 채웠다(`POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `DBHUB_RO_PASSWORD`, `DBHUB_DSN`).
  - 커밋 이력에서 비밀값 모양의 문자열은 찾지 못했다. `.env`가 커밋된 이력도 없다.
- [x] DB 변경: 스키마 변경 없음(마이그레이션 0개). Flyway 기록 테이블만 생긴다. 운영 DB는 없다.
- [x] 문제 시 되돌리는 방법:
  - 병합 커밋을 `git revert -m 1 <병합 커밋>`으로 되돌린다.
  - local 프로필이라 운영 서버 작업은 없다.
  - 로컬은 `docker compose down`(데이터까지 지우려면 `-v`).
- 병합 뒤 확인할 것:
  - main push에서 `deploy.yml` test job이 처음 실제로 돈다. 외부 배포 job은 건너뛴다.
  - Dependabot이 main 설정으로 돈다(Insights → Dependency graph → Dependabot).
  - 병합된 main을 로컬 compose로 다시 띄워 상태 확인 주소를 호출한다.
- PR: #10 (`infra/webapp-infra` → `main`)
