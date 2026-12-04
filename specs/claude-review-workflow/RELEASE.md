# 출시 체크리스트: claude-review-workflow (/tweak, PR #15)

- [x] PLAN 승인(2026-12-05 03:09)
- [x] 바뀐 파일이 `## 만들 파일`과 같다: `.github/workflows/claude.yml`(+ PLAN·이 문서)
- [x] actionlint 통과, 백엔드·프론트엔드 회귀 시험 통과, 로컬 compose 상태 확인 200
- [x] PR CI 통과(첫 커밋 b4810c1). 정정 커밋 54d5394의 CI는 병합 전에 다시 본다
- [x] reviewer 필수 0. 맞는 선택 의견 1개 반영(트리거별 실행 ref 설명)
- [x] 권한은 `contents: read`, `pull-requests: write`, `issues: write`뿐. `github_token`으로 job 토큰만 쓴다
- [x] 비밀값을 레포에 쓰지 않았다(시크릿 이름만 참조)
- [x] DB 변경 없음. 운영 배포 대상 없음(deploy_profile local, 워크플로 파일만 추가)
- [ ] 사람 확인(선택, 병합 전): PR #15 코드 줄 댓글에 `@claude`를 달아 답글이 오는지
- [ ] 병합 뒤: 이슈 또는 PR 대화 댓글에 `@claude`를 달아 답글이 오는지
- 되돌리기: 병합 커밋 revert(워크플로 파일 하나만 사라짐)
