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
          .isInstanceOf(SQLException.class);
    }
  }

  @Test
  @DisplayName("dbhub_ro는 행을 넣을 수 없다")
  void readonlyUserCannotInsert() throws SQLException {
    try (Connection readonly = connectAsReadonly();
        Statement statement = readonly.createStatement()) {
      assertThatThrownBy(() -> statement.execute("INSERT INTO " + PROBE_TABLE + " VALUES (2)"))
          .isInstanceOf(SQLException.class);
    }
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
