---
paths:
  - "**/*.ts"
  - "**/*.tsx"
---
<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->
common/coding-style.md를 확장한다.

# TypeScript(React) 코딩 스타일

## 도구

- 빌드: Vite. 명령은 `.harness/commands.md`를 따른다.
- 포맷: Prettier. 린트: ESLint(typescript-eslint, react-hooks 규칙 포함).
- 타입 검사: `tsc --noEmit`이 통과해야 한다. `strict: true`를 끄지 않는다.

## 관례

- 이름: 컴포넌트·타입 `PascalCase`, 변수·함수 `camelCase`, 상수 `UPPER_SNAKE_CASE`. 컴포넌트 파일은 `PascalCase.tsx`.
- `any`를 쓰지 않는다. 모르는 외부 데이터는 `unknown`으로 받고 좁혀서 쓴다.
- 함수 컴포넌트와 훅만 쓴다. 상태는 바꾸지 않고 새 값으로 갈아 끼운다.
- 서버 호출은 `api/` 같은 한 곳에 모으고, 백엔드 공통 응답 모양(common/patterns.md)을 타입으로 정의해 쓴다.
- 사용자 입력을 `dangerouslySetInnerHTML`로 넣지 않는다.
- 폴더는 기능별로 묶는다(예: `features/todo/`).
