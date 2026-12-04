---
paths:
  - "**/*.test.ts"
  - "**/*.test.tsx"
---
<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->
common/tests.md를 확장한다.

# TypeScript(React) 시험

## 도구

- Vitest + React Testing Library(jsdom). 실행 명령은 `.harness/commands.md`를 따른다.

## 관례

- 시험 파일은 대상 옆에 `<이름>.test.ts(x)`로 둔다.
- 구현 세부가 아니라 사용자가 보는 것으로 확인한다: `getByRole`·`getByText`를 먼저 쓰고 `data-testid`는 마지막 수단으로 쓴다.
- 서버 호출은 시험에서 가짜로 바꾼다(예: `vi.mock` 또는 fetch 대체). 실제 백엔드에 붙지 않는다.
- `it` 설명에 무엇을 확인하는지 한국어로 적는다.
