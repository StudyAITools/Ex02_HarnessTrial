package dev.harnesstrial;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/** B4: app은 테이블을 만들 수 있고, dbhub_ro는 app이 만든 테이블을 읽기만 한다(DESIGN 3절). */
class DbAccountsTest {

  private static final String PROBE_TABLE = "account_probe";

  /** PostgreSQL SQLSTATE: 권한 부족. */
  private static final String INSUFFICIENT_PRIVILEGE = "42501";

  /** PostgreSQL SQLSTATE: 읽기 전용 트랜잭션에서 쓰기 시도(default_transaction_read_only). */
  private static final String READ_ONLY_TRANSACTION = "25006";

  /** 테이블을 만드는 시험이라 전용 DB를 쓴다. */
  private static TestDatabase database;

  @BeforeAll
  static void startDatabase() throws SQLException {
    database = new TestDatabase().start();
    try (Connection app = connectAsApp();
        Statement statement = app.createStatement()) {
      statement.execute("CREATE TABLE " + PROBE_TABLE + " (id integer PRIMARY KEY)");
      statement.execute("INSERT INTO " + PROBE_TABLE + " VALUES (1)");
    }
  }

  @AfterAll
  static void stopDatabase() {
    database.stop();
  }

  @Test
  @DisplayName("app은 슈퍼유저가 아니고 역할·DB를 만들 수 없다")
  void appUserHasNoAdminPrivileges() throws SQLException {
    try (Connection app = connectAsApp();
        Statement statement = app.createStatement();
        ResultSet role =
            statement.executeQuery(
                "SELECT rolsuper, rolcreaterole, rolcreatedb FROM pg_roles"
                    + " WHERE rolname = current_user")) {
      assertThat(role.next()).isTrue();
      assertThat(role.getBoolean("rolsuper")).isFalse();
      assertThat(role.getBoolean("rolcreaterole")).isFalse();
      assertThat(role.getBoolean("rolcreatedb")).isFalse();
    }
  }

  @Test
  @DisplayName("dbhub_ro는 app이 만든 테이블을 읽을 수 있다")
  void readonlyUserCanSelectTablesCreatedByApp() throws SQLException {
    try (Connection readonly = connectAsReadonly();
        Statement statement = readonly.createStatement();
        ResultSet rows = statement.executeQuery("SELECT count(*) FROM " + PROBE_TABLE)) {
      rows.next();
      assertThat(rows.getInt(1)).isEqualTo(1);
    }
  }

  @Test
  @DisplayName("dbhub_ro는 테이블을 만들 수 없다")
  void readonlyUserCannotCreateTable() throws SQLException {
    try (Connection readonly = connectAsReadonly();
        Statement statement = readonly.createStatement()) {
      assertThatThrownBy(() -> statement.execute("CREATE TABLE readonly_probe (id integer)"))
          .isInstanceOfSatisfying(SQLException.class, DbAccountsTest::assertRefusedAsReadonly);
    }
  }

  @Test
  @DisplayName("dbhub_ro는 행을 넣을 수 없다")
  void readonlyUserCannotInsert() throws SQLException {
    try (Connection readonly = connectAsReadonly();
        Statement statement = readonly.createStatement()) {
      assertThatThrownBy(() -> statement.execute("INSERT INTO " + PROBE_TABLE + " VALUES (2)"))
          .isInstanceOfSatisfying(SQLException.class, DbAccountsTest::assertRefusedAsReadonly);
    }
  }

  /** 연결·문법 오류가 아니라 권한 부족이나 읽기 전용 트랜잭션으로 거부됐는지 본다. */
  private static void assertRefusedAsReadonly(SQLException error) {
    assertThat(error.getSQLState()).isIn(INSUFFICIENT_PRIVILEGE, READ_ONLY_TRANSACTION);
  }

  private static Connection connectAsApp() throws SQLException {
    return DriverManager.getConnection(
        database.jdbcUrl(), TestDatabase.APP_USER, database.appPassword());
  }

  private static Connection connectAsReadonly() throws SQLException {
    return DriverManager.getConnection(
        database.jdbcUrl(), TestDatabase.READONLY_USER, database.readonlyPassword());
  }
}
