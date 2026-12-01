# CLAUDE.md — <앱 이름>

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
<폴더 구조와 각 폴더의 역할>
```

## 검증 명령

빌드·시험·린트·실행 명령은 `.harness/commands.md`에 있다. 모든 검증·훅·CI가 이 파일의 명령을 쓴다.

## 규칙 파일 (`.claude/rules/`)

| 파일 | 언제 읽히나 |
| --- | --- |
| `common/coding-style.md`, `common/patterns.md`, `common/security.md`, `common/commits.md` | 항상 |
| `common/tests.md` | 시험 파일을 다룰 때 |
| `<언어>/...` | 그 언어 파일을 다룰 때 (3-0에서 고른 언어만) |

- 언어별 규칙을 새로 만들거나 고치면, 회고 때 claude 레포 `templates/rules/`로 가져올 후보로 올린다.
