# MCP 사용 안내 (앱 레포용, M6)

MCP 정의는 `.claude/templates/mcp-servers.json`에 모아 두었다(D133). 앱 레포는 3-0에서 고른 서버만 `.mcp.json`에 옮긴다.

## 켜는 법

1. Context7·Serena는 항상 켠다: /harness-copy가 이 둘만 든 기본 `.mcp.json`을 넣는다(이미 있으면 덮어쓰지 않음, D147). 그 밖의 서버는 프로젝트 종류에 맞게 고르고(3-0 표), 새로 켜는 서버는 4-7 점검과 사람 승인을 거친다.
2. **DBHub는 따로 묻지 않는다(D143).** 기획에서 DB를 쓰기로 정하면 설계 `## 만들 파일`에 넣고, 구현 때 자동으로 켠다: `.mcp.json`에 dbhub 항목, `.harness/dbhub.toml`(lazy·읽기 전용·행 수 제한), 로컬 compose DB에 읽기 전용 계정을 만드는 초기화(`templates/db-readonly-init.sh`), `.env`(커밋 안 됨)에 그 계정의 `DBHUB_DSN`. 운영 DB 주소는 절대 넣지 않는다.
3. 고른 서버의 항목을 `mcp-servers.json`에서 `.mcp.json`의 `mcpServers`로 그대로 옮기고 `.harness/config.json`의 `mcp_enabled`에 이름을 적는다.
4. Claude Code를 다시 켜고 `/mcp`(또는 `claude mcp list`)로 연결을 확인한다. 처음 켤 때 프로젝트 MCP 승인 창이 뜬다.

## 단계별로 쓰는 MCP (gate_mcp.py 기본표, config `mcp_by_phase`로 바꿈)

| phase | 쓸 수 있는 MCP | 쓰는 일 |
| --- | --- | --- |
| plan | 없음 | 기획은 대화와 문서만 |
| design | serena, dbhub, context7 | 영향 범위(심볼·참조), 실제 스키마, 버전별 공식 문서 |
| design_approved | serena, context7 | 이슈 나누기 전 코드·문서 확인 |
| implement | context7, serena, dbhub | 공식 문서 확인, 비슷한 함수·참조 찾기, 마이그레이션 뒤 스키마 확인 |
| verify | dbhub, playwright | 데이터 확인, 화면 흐름 확인 |
| local_deployed | playwright, dbhub | 로컬 배포 화면·데이터 확인 |
| pr_open | 없음 | — |
| review | dbhub, playwright | 리뷰 중 데이터·화면 확인 |
| merged | 없음 | — |
| retro | notion | config `notion_notes`가 true일 때 정리 |

idle은 제한하지 않는다. 표 밖에서 꼭 써야 하면 사용자에게 알리고 config `mcp_always`에 넣는다.

## 서버별

| 서버 | 쓰는 법 | 주의 |
| --- | --- | --- |
| Context7 | 원격(키 없이 시작). 라이브러리 이름 → 문서 조회 | 질문 내용이 외부 서비스로 간다. 코드·비밀값·내부 이름을 넣지 않는다 |
| Serena | 심볼 개요, 정의, 참조, 구현 찾기(읽기 전용) | 편집 도구는 꺼 두었고(serena-context.yml) gate_mcp도 막는다(D134). 파일은 Edit·Write로 고친다. 결과의 `start_line`은 0부터 센다(파일 줄 번호 = 값 + 1). 웹 대시보드는 끈다(`--enable-web-dashboard False`: 로컬 포트, 소식·새 버전 확인 없음), 사용 정보 보내기도 끈다(`SERENA_USAGE_REPORTING=false`, D136). 언어 서버를 처음 받을 때만 PyPI에 접속한다 |
| DBHub | 로컬 개발 DB에 읽기 전용(`readonly`), 행 수 제한(`max_rows`), 시간 제한. `lazy = true`라 DB가 없어도 켜지고, DB가 뜨면 다음 쿼리부터 세션을 다시 켜지 않아도 붙는다 | 접속 문자열은 프로젝트 `.env`의 `DBHUB_DSN`(DBHub가 직접 읽음, 읽기 전용 계정). DB가 없을 때 조회하면 `SOURCE_UNREACHABLE` → DB를 띄우고 다시 조회한다. `.env`에 `READONLY`·`MAX_ROWS` 이름을 쓰면 DBHub가 켜지지 않는다. 운영 DB에는 붙지 않는다 |
| Playwright | MCP가 아니라 CLI: `npx -y @playwright/cli@0.1.25 open <주소>` → `snapshot` → `fill`·`click` → `close` | 프로젝트에 `.playwright-cli/`가 생긴다(git 제외). 스크린샷은 레이아웃을 볼 때만 |
| Notion | 회고 단계만 | 앱 작업 기록은 기본으로 쓰지 않는다(D29) |

## 레포 밖에 생기는 것과 지우는 법 (M6 설치 기준)

| 도구 | 생기는 곳 | 지우는 명령 |
| --- | --- | --- |
| uv 0.13.10 (mise) | `~/.local/share/mise/installs/uv/0.13.10` | `mise uninstall uv@0.13.10` |
| Serena 2.1.0 | `~/.local/share/uv/tools/serena-agent`, `~/.local/bin/serena*`, `~/.local/share/uv/python`(3.13) | `$(mise where uv@0.13.10)/uv-x86_64-unknown-linux-gnu/uv tool uninstall serena-agent` 뒤 `rm -rf ~/.local/share/uv/python` |
| Serena 실행 기록·설정 | `~/.serena`(설정, 로그), 프로젝트 `.serena/`(git 제외) | `rm -rf ~/.serena`, 프로젝트에서 `rm -rf .serena` |
| Python 언어 서버(pyright) | `~/.cache/uv`(uvx가 받음) | `uv cache clean`(위 uv 경로) |
| DBHub 2.1.0 | `~/.npm/_npx/<해시>` | `npm cache clean --force`는 npm 캐시 전체를 지우므로, 해당 `_npx/<해시>` 폴더만 지운다 |
| Playwright CLI 0.1.25 | `~/.npm/_npx/<해시>`, 브라우저 `~/.cache/ms-playwright` | `rm -rf ~/.cache/ms-playwright`, 해당 `_npx/<해시>` 폴더 |
