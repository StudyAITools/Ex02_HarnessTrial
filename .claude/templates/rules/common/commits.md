<!-- 출처: affaan-m/ECC rules/common/git-workflow.md (MIT, d2ef268)의 메시지 형식과 PR 순서. ECC 설치 안내는 빼고 지시서 3-3(D46)의 커밋 단위를 더했다. -->

# 커밋과 PR (공통)

## 커밋

- 단위는 줄 수가 아니라 의미로 나눈다: TODO 항목 하나 또는 고치는 오류 하나가 커밋 하나다(D46).
- 메시지 첫 줄에 무엇을 왜 바꿨는지 쓴다. 형식: `<type>: <설명>` (type: feat, fix, refactor, docs, test, chore, perf, ci)
- 하위 이슈 하나 = 브랜치 하나. main에 직접 커밋·push하지 않는다(하네스가 막는다).

## PR

1. 마지막 커밋만이 아니라 브랜치 전체 변경을 본다: `git diff <기준 브랜치>...HEAD`
2. 본문에 `Closes #<이슈 번호>`, 실행한 검사와 결과, 바뀐 시험과 이유, DB 변경 여부, 되돌리는 방법을 적는다(PR 템플릿).
3. 새 브랜치는 `git push -u origin <브랜치>`로 올린다.
