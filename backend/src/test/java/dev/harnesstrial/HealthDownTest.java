package dev.harnesstrial;

import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.http.HttpStatus;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.json.JsonCompareMode;
import org.springframework.test.web.servlet.client.RestTestClient;

/** B3: DB 연결이 health 상태에 들어 있어서, DB가 멈추면 DOWN(503)이 된다. */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
@DirtiesContext
class HealthDownTest {

  /** 이 시험이 멈추는 전용 DB. 다른 시험과 함께 쓰지 않는다. */
  private static final TestDatabase DATABASE = new TestDatabase().start();

  @DynamicPropertySource
  static void database(DynamicPropertyRegistry registry) {
    DATABASE.registerAppDataSource(registry);
  }

  @AfterAll
  static void stopDatabase() {
    DATABASE.stop();
  }

  @Autowired private RestTestClient restClient;

  @Test
  @DisplayName("DB가 멈추면 health는 세부 내용 없이 DOWN과 503을 돌려준다")
  void healthIsDownWhenDatabaseStops() {
    restClient.get().uri("/actuator/health").exchange().expectStatus().isOk();

    DATABASE.stop();

    restClient
        .get()
        .uri("/actuator/health")
        .exchange()
        .expectStatus()
        .isEqualTo(HttpStatus.SERVICE_UNAVAILABLE)
        .expectBody()
        .json("{\"status\":\"DOWN\"}", JsonCompareMode.STRICT);
  }
}
