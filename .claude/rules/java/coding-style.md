---
paths:
  - "**/*.java"
  - "**/*.gradle.kts"
---
<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->
common/coding-style.md를 확장한다.

# Java 코딩 스타일

## 도구

- 빌드: Gradle(Kotlin DSL). 명령은 `.harness/commands.md`를 따른다.
- 포맷: Spotless + google-java-format. 손으로 정렬하지 않고 `spotlessApply`에 맡긴다.
- 린트: Checkstyle. 경고를 끄려면 이유를 주석으로 남긴다.
- 타입 검사: `compileJava` 컴파일이 통과해야 한다.

## 관례

- 이름: 클래스 `PascalCase`, 메서드·변수 `camelCase`, 상수 `UPPER_SNAKE_CASE`, 패키지는 소문자.
- 패키지는 기능·도메인별로 나눈다(예: `todo`, `user`). `controller`·`service` 같은 종류별 최상위 패키지는 만들지 않는다.
- 의존성은 생성자 주입으로 받고 필드는 `final`로 둔다. 필드 주입(`@Autowired` 필드)은 쓰지 않는다.
- 요청·응답 DTO는 `record`로 만들고, JPA 엔티티를 API 밖으로 직접 내보내지 않는다.
- JPA 엔티티는 관례상 고쳐 쓴다(common의 "바꾸지 않고 새로 만들기" 예외). 대신 setter를 열어 두지 말고 의미 있는 메서드로 상태를 바꾼다.
- `null`을 돌려주기보다 `Optional`(조회 결과)이나 예외를 쓴다. `Optional`을 필드·인자로 쓰지 않는다.
- 예외는 `@RestControllerAdvice` 한 곳에서 공통 응답 모양(common/patterns.md)으로 바꾼다. `catch` 후 무시하지 않는다.
- 입력 검증은 Bean Validation(`@Valid`, `@NotBlank` 등)으로 경계에서 한다.
