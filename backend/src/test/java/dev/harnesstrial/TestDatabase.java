package dev.harnesstrial;

import java.nio.file.Path;
import java.util.UUID;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.MountableFile;

/**
 * 시험용 PostgreSQL. 운영(compose)과 같은 docker/db-init 스크립트로 app·dbhub_ro 계정을 만든다(DESIGN 3절).
 *
 * <p>비밀번호는 코드에 두지 않고 실행할 때마다 만든다(common/security.md). 앱은 슈퍼유저가 아니라 app 계정으로 붙는다.
 */
final class TestDatabase {

  /** compose.yaml의 db 이미지와 같은 태그로 맞춘다. */
  static final String IMAGE = "postgres:17.12-alpine3.24";

  static final String DATABASE = "app";
  static final String APP_USER = "app";
  static final String READONLY_USER = "dbhub_ro";

  private static final String ADMIN_USER = "postgres";
  private static final String INIT_DIR_IN_CONTAINER = "/docker-entrypoint-initdb.d/";
  private static final int SCRIPT_MODE = 0755;
  private static final Path INIT_DIR =
      Path.of("..", "docker", "db-init").toAbsolutePath().normalize();

  private static TestDatabase shared;

  private final PostgreSQLContainer container;
  private final String appPassword = UUID.randomUUID().toString();
  private final String readonlyPassword = UUID.randomUUID().toString();

  TestDatabase() {
    container =
        new PostgreSQLContainer(IMAGE)
            .withDatabaseName(DATABASE)
            .withUsername(ADMIN_USER)
            .withPassword(UUID.randomUUID().toString())
            .withEnv("APP_DB_PASSWORD", appPassword)
            .withEnv("DBHUB_RO_PASSWORD", readonlyPassword)
            .withCopyFileToContainer(
                MountableFile.forHostPath(INIT_DIR, SCRIPT_MODE), INIT_DIR_IN_CONTAINER);
  }

  /** 여러 시험 클래스가 함께 쓰는 컨테이너. 데이터를 바꾸는 시험은 새 인스턴스를 쓴다. */
  static synchronized TestDatabase shared() {
    if (shared == null) {
      shared = new TestDatabase().start();
    }
    return shared;
  }

  TestDatabase start() {
    container.start();
    return this;
  }

  void stop() {
    container.stop();
  }

  String jdbcUrl() {
    return container.getJdbcUrl();
  }

  String appPassword() {
    return appPassword;
  }

  String readonlyPassword() {
    return readonlyPassword;
  }

  /** 앱이 app 계정으로 이 DB에 붙도록 Spring 설정을 넣는다. */
  void registerAppDataSource(DynamicPropertyRegistry registry) {
    registry.add("spring.datasource.url", this::jdbcUrl);
    registry.add("spring.datasource.username", () -> APP_USER);
    registry.add("spring.datasource.password", this::appPassword);
  }
}
