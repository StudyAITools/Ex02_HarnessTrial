package dev.harnesstrial;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.client.RestTestClient;

/** B2: health 말고 다른 Actuator 엔드포인트는 공개되지 않는다. */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class ActuatorExposureTest {

  @DynamicPropertySource
  static void database(DynamicPropertyRegistry registry) {
    TestDatabase.shared().registerAppDataSource(registry);
  }

  @Autowired private RestTestClient restClient;

  @ParameterizedTest(name = "{0}는 404")
  @ValueSource(
      strings = {
        "/actuator/info",
        "/actuator/env",
        "/actuator/flyway",
        "/actuator/beans",
        "/actuator/health/db"
      })
  @DisplayName("health 말고 다른 Actuator 엔드포인트와 health 하위 경로는 404다")
  void otherActuatorEndpointsAreNotExposed(String path) {
    restClient.get().uri(path).exchange().expectStatus().isNotFound();
  }
}
