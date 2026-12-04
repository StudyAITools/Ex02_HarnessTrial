---
paths:
  - "**/src/test/**/*.java"
---
<!-- 하네스 후보: 3-0에서 새로 씀. h-retro가 claude 레포 templates/rules/로 가져올 후보로 올린다(D118) -->
common/tests.md를 확장한다.

# Java 시험

## 도구

- JUnit 5 + Spring Boot Test + AssertJ. 실행 명령은 `.harness/commands.md`를 따른다.
- DB가 닿는 시험은 실제 PostgreSQL에서 돌린다(Testcontainers 또는 설계에서 정한 대안). H2로 대신하지 않는다.

## 관례

- 시험 클래스는 대상 이름 + `Test`(예: `TodoServiceTest`), 같은 패키지 경로의 `src/test/java`에 둔다.
- 메서드 이름이나 `@DisplayName`에 무엇을 확인하는지 한국어로 적는다.
- 범위에 맞는 가장 가벼운 시험을 고른다: 순수 로직은 단위 시험, 저장소는 `@DataJpaTest`, API는 `@WebMvcTest`, 전체 흐름만 `@SpringBootTest`.
- 시험끼리 데이터를 공유하지 않는다. 각 시험이 필요한 데이터를 직접 만든다.
