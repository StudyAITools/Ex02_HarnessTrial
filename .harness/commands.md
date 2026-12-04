# 검증 명령

모든 명령은 레포 루트에서 실행한다. 호스트에 JDK·Node가 없어도 Docker 안에서 돈다(DESIGN 4절).
CI(`ci.yml`·`deploy.yml`)와 하네스 훅은 제목에 "테스트"가 든 절의 명령만 시험 명령으로 읽는다. 다른 절 제목에는 그 낱말을 쓰지 않고, 명령 줄에 `#` 주석을 달지 않는다(DESIGN 9절).

## 테스트

`scripts/backend.sh ./gradlew check`

`scripts/frontend.sh npm run check`

## 커밋 전 검사

- 타입: `scripts/backend.sh ./gradlew compileJava compileTestJava`
- 포맷·린트·안 쓰는 코드: `scripts/backend.sh ./gradlew spotlessCheck checkstyleMain checkstyleTest pmdMain pmdTest`
- 프론트엔드 타입: `scripts/frontend.sh npm run typecheck`
- 프론트엔드 린트·안 쓰는 코드: `scripts/frontend.sh npm run lint`
- 프론트엔드 포맷: `scripts/frontend.sh npm run format:check`

## 포맷 고치기

파일을 고치는 명령이라 커밋 전 검사에 넣지 않는다.

`scripts/backend.sh ./gradlew spotlessApply`

`scripts/frontend.sh npm run format`

## 빌드

`scripts/backend.sh ./gradlew bootJar`

`scripts/frontend.sh npm run build`
