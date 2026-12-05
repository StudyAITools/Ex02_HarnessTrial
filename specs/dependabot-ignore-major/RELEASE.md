# 출시 체크리스트: dependabot-ignore-major (/tweak, PR #17)

- [x] PLAN 승인(2026-12-05 18:47). 방식은 사용자 결정으로 `ignore` 대신 `allow`(minor·patch)
- [x] 바뀐 파일이 `## 만들 파일`과 같다: `.github/dependabot.yml`(+ PLAN·이 문서)
- [x] 다섯 생태계 모두 allow 규칙(YAML 파싱으로 확인). groups·schedule·open-pull-requests-limit는 그대로
- [x] 백엔드·프론트엔드 회귀 시험 통과, compose 기동 뒤 smoke S1~S8 통과
- [x] PR CI 통과(첫 커밋 f3b2f2f). 마지막 커밋의 CI는 병합 전에 다시 본다
- [x] reviewer 필수 0. docker 계열에서 direct가 매칭되지 않을 위험은 dependabot-core 소스로 확인(docker-compose 파서는 직접 보지 못함)
- [x] 비밀값·DB 변경 없음. 운영 배포 대상 없음(설정 파일만)
- [ ] 병합 뒤: Dependabot "Check for updates" 또는 다음 월요일 실행에서 메이저 PR이 다시 열리지 않고, 마이너·패치 PR은 열리는지
- [ ] 병합 뒤: PR #11·#12·#13 닫기(이유는 PR #17 본문 "병합 뒤 닫을 Dependabot PR")
- 되돌리기: 병합 커밋 revert(메이저 업데이트 PR이 다시 열림)
