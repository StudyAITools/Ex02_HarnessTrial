---
paths:
  - "**/*.ts"
  - "**/*.tsx"
---
<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->
common/coding-style.md를 확장한다.

# TypeScript(React) 코딩 스타일

## 도구

- 빌드: Vite. 명령은 `.harness/commands.md`를 따른다. 호스트에 Node가 없으면 `scripts/frontend.sh npm run <스크립트>`로 Docker 안에서 실행한다.
- 포맷: Prettier. 린트: ESLint flat config(typescript-eslint, react-hooks 규칙 포함).
- 안 쓰는 코드: ESLint `@typescript-eslint/no-unused-vars`(error)와 tsconfig `noUnusedLocals`·`noUnusedParameters`.
- 타입 검사: `tsc -b`(`npm run typecheck`)가 통과해야 한다. `strict: true`를 끄지 않는다.
  - `tsc --noEmit`이 아닌 이유: Vite식 `tsconfig.json`은 `files: []`와 `references`만 가진 묶음이라 `tsc --noEmit`은 검사할 파일 없이 통과한다. references를 따라가는 `tsc -b`를 쓰고, 각 `tsconfig.*.json`에 `noEmit: true`를 둔다.
- TypeScript 버전: typescript-eslint가 지원하는 범위 안으로 고정한다(지금 6.0.x, typescript-eslint 8.74는 `<6.1`만 지원). 최신 TypeScript로 올리기 전에 typescript-eslint의 peer 범위를 먼저 확인한다.
- 묶음: `npm run check` = 타입·린트·포맷·시험.

## 관례

- 이름: 컴포넌트·타입 `PascalCase`, 변수·함수 `camelCase`, 상수 `UPPER_SNAKE_CASE`. 컴포넌트 파일은 `PascalCase.tsx`.
- `any`를 쓰지 않는다. 모르는 외부 데이터는 `unknown`으로 받고 좁혀서 쓴다.
- 함수 컴포넌트와 훅만 쓴다. 상태는 바꾸지 않고 새 값으로 갈아 끼운다.
- 서버 호출은 `api/` 같은 한 곳에 모으고, 백엔드 공통 응답 모양(common/patterns.md)을 타입으로 정의해 쓴다.
- 사용자 입력을 `dangerouslySetInnerHTML`로 넣지 않는다.
- 폴더는 기능별로 묶는다(예: `features/todo/`).
