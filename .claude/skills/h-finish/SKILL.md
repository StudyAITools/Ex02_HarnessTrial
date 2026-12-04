---
name: h-finish
description: "하네스가 설치된 앱 레포(.harness/config.json이 있는 레포)에서 검증이 끝난 뒤 배포 단계를 진행한다. 로컬 Docker로 운영과 같은 구성으로 띄워 확인하고, 기능 브랜치를 push해 PR을 연다. 리뷰가 끝나면 출시 체크리스트를 보여 주고 사람의 /approve(운영 배포 승인)를 기다린 뒤 main에 병합한다. config.json이 없는 레포에서는 쓰지 않는다."
---
<!-- 출처(MIT): obra/superpowers skills/finishing-a-development-branch (22f0b46) — 시험 확인 → 통합 → 정리 순서.
     garrytan/gstack setup-deploy(읽기만)의 "배포 설정은 한 번만 알아낸다"(D56). 원본의 로컬 병합 선택지와 worktree 정리는 가져오지 않음 -->

# h-finish — 로컬 확인 · PR · 운영 배포

## A. 로컬 확인 → PR (h-verify 통과 뒤)

0. config `deploy_profile`을 읽는다(D149): `local`(로컬만) 또는 `external`(외부 플랫폼). 비어 있으면 `local`로 본다.
1. 배포 설정을 처음 한 번만 알아내 `.harness/deploy.md`에 적는다. `local`이면 로컬 실행 명령과 상태 확인 주소만, `external`이면 플랫폼, 빌드·배포 명령, 운영 주소와 상태 확인 주소, 필요한 시크릿 이름까지. 이미 있으면 다시 찾지 않는다.
2. 로컬에서 운영과 같은 Docker 구성(compose)으로 띄우고(`.harness/commands.md`의 실행 명령) 상태 확인 주소를 한 번 호출한다. 이 레포의 compose 프로젝트 것만 만들고 지운다. Docker 구성이 아직 없으면 실행 명령으로 확인한다. 두 프로필 모두 이 단계는 같다.
3. phase를 `local_deployed`로 바꾼다(시험 통과 기록이 있어야 된다).
4. 원격이 있으면 기능 브랜치를 push하고(`git push -u origin <브랜치>`, main으로는 막힘) PR을 연다. 본문은 `.github/pull_request_template.md` 형식: `Closes #<이슈>`, 실행한 검사와 결과, 바뀐 시험과 이유, DB 변경, 되돌리는 방법. 칸반이 있으면 "리뷰 중". phase를 `pr_open`으로 바꾸고 h-review로 넘긴다. 원격이 없으면 push·PR을 건너뛰고 그 사실을 알린다.

## B. 출시 체크리스트 (h-review에서 필수가 없을 때)

1. `.claude/templates/RELEASE.md`를 `specs/<이름>/RELEASE.md`로 복사해 앞 단계 결과로 채운다: 시험 통과, 바뀐 시험과 이유(.harness/test-changes.md), 리뷰 필수 해결, 시크릿 준비(빠진 이름은 넣는 곳까지 안내, D95), DB 변경, 되돌리는 방법.
2. state.json `release`에 경로를 연결한다(review 단계에서만 된다). 연결하지 않으면 운영 배포 승인이 기록되지 않는다(D103).
3. 체크리스트를 몇 줄로 보여 주고 **`/approve`(운영 배포 승인)를 입력해 달라고 하고 멈춘다.**

## C. 병합 (phase merged = 운영 배포 승인 뒤)

1. `gh pr merge <번호> --squash --delete-branch`로 병합한다. 승인 기록 전에는 훅이 막는다(D126).
2. main push로 도는 배포 워크플로를 `gh run watch`로 지켜본다. `external`이면 배포와 상태 확인 결과를 알리고, 실패하면 워크플로가 연 원인 후보 이슈를 알려 준다(되돌릴지는 사람이 정함, 자동 롤백 없음). `local`이면 워크플로는 시험까지만 돌고 외부 배포 job은 건너뛴다. 병합된 main을 로컬 compose로 다시 띄워 상태 확인 주소를 한 번 호출하고 결과를 알린다.
3. 칸반이 있으면 "완료". phase를 `retro`로 바꾸고 h-retro로 넘긴다.

## 배포 프로필 바꾸기

- 로컬로 시작했다가 실제 서버에 올리기로 하면 사람이 정한 뒤 바꾼다: config `deploy_profile`을 `external`로, 그때 플랫폼을 고르고(`deploy.yml`의 그 플랫폼 블록 주석 해제, "배포 플랫폼 미선택" 단계 삭제), 운영 시크릿 이름을 `REQUIRED_SECRETS`와 env에 적고(D139), `.harness/deploy.md`에 운영 주소와 상태 확인 주소를 더한다. 인프라·설정 변경이라 /infra나 /tweak으로 진행한다.
- 외부에서 로컬만으로 되돌릴 때도 config 값만 `local`로 바꾸면 배포 워크플로가 외부 배포를 건너뛴다.

- PR의 CI나 배포 실행이 `action_required`로 job 없이 붙잡히면(공개 레포에서 GitHub이 "This workflow file may be malicious"로 판단) 성공으로도 실패로도 보지 않는다. 실행 주소(`gh run view <번호> --json url`)와 경고 문구를 사람에게 알리고 멈춘다. 승인은 쓰기 권한자가 웹에서만 하고, 하네스는 승인·`gh run rerun`·워크플로 수정으로 우회하지 않는다. 원인 후보로 시크릿을 한꺼번에 넘기는 식이 있는지 먼저 본다(D139, D140).

## 변명 반박표

| 핑계 | 반박 |
| --- | --- |
| "로컬은 됐을 테니 바로 push" | 로컬에서 운영과 같은 구성으로 확인한 뒤에만 push한다(D13) |
| "승인은 받은 셈이니 병합하자" | 운영 배포 승인은 사람이 /approve를 입력해야 기록되고, 그 전 병합은 훅이 막는다 |
| "배포 실패했으니 바로 되돌리자" | 되돌리기는 사람이 정한다. 원인 후보만 알린다 |
