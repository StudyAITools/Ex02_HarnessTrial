# PLAN: @claude 댓글 리뷰 워크플로 (/tweak)

- 바꿀 파일·위치: `.github/workflows/claude.yml`(새 파일). 참고: claude 레포 `.github/workflows/claude.yml`
- 바꿀 내용:
  - 이슈 댓글·PR 댓글(`issue_comment`)과 PR 코드 줄 댓글(`pull_request_review_comment`)에 `@claude`가 있으면 `anthropics/claude-code-action`이 돈다.
  - 권한은 `contents: read`, `pull-requests: write`, `issues: write` 세 개만 둔다. `github_token: ${{ secrets.GITHUB_TOKEN }}`을 넘겨 이 권한이 실제로 적용되게 한다. 그러면 코드는 바꾸지 못하고 댓글만 단다.
  - 인증은 `secrets.CLAUDE_CODE_OAUTH_TOKEN`(사용자가 넣어 둠)을 쓴다. Action은 커밋 SHA로 고정한다.
- 확인할 테스트:
  - 지금 확인: actionlint 통과.
  - 병합 전에 확인할 수 있는 것: 이 PR의 코드 줄 댓글에 `@claude`를 달면 실행되고 답한다. job 권한이 위 3개뿐이다.
  - 병합 뒤 확인: 이슈 댓글과 PR 대화 댓글에서 `@claude`가 실행된다.

## 만들 파일
.github/workflows/claude.yml

## 결정과 이유
- `github_token`을 넘기는 이유: 넘기지 않으면 action이 OIDC로 Claude GitHub App 토큰을 받아 쓴다. 그 토큰의 권한은 App 설치 권한을 따르고, 워크플로 `permissions`로 줄어들지 않는다. 넘기면 job에 선언한 권한만 가진 `GITHUB_TOKEN`을 쓴다(공식 문서와 `src/github/token.ts`, Context7로 확인). 대신 답글 작성자가 `claude[bot]`이 아니라 `github-actions[bot]`으로 보인다.
- `id-token: write`는 넣지 않는다(사용자 결정). `github_token`과 OAuth 토큰을 쓰면 OIDC 교환을 하지 않아 이 권한이 쓰이지 않는다.
- 참고 워크플로에 있는 `issues`(opened·assigned)와 `pull_request_review`(submitted) 트리거는 요청 범위(댓글 세 종류) 밖이라 넣지 않는다. 참고 워크플로의 `actions: read`(CI 결과 읽기)도 요청한 권한 목록 밖이라 넣지 않는다.
- 호출 제한(기본값 그대로): 쓰기 권한이 있는 사람만 action을 부를 수 있다. 포크 PR에서는 건너뛴다(`allow_fork_prs` 기본 false). `allowed_non_write_users`는 쓰지 않는다. 공개 레포라 아무나 토큰 사용량을 쓰게 하지 않는다.

## 가정함
- 실행되는 파일 위치(GitHub 문서 "Events that trigger workflows"로 확인, PR 리뷰에서 정정): `issue_comment`는 기본 브랜치(main)의 파일로 돈다. `pull_request_review_comment`는 PR 병합 ref(`refs/pull/N/merge`)의 파일로 돈다.
- Action 버전(구현 때 확정): claude-code-action v1.0.294(`8691f69327002595490e21392d8cf8d0308763df`, 2026-12-05 기준 `v1`이 가리키는 커밋), checkout은 레포가 이미 쓰는 v7.0.1 SHA.
- 시크릿 `CLAUDE_CODE_OAUTH_TOKEN`이 레포에 있다(사용자 말). 값과 존재 여부는 확인하지 않는다.
