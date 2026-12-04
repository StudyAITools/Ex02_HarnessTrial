package dev.harnesstrial;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * B5: 시험용 Postgres 이미지와 compose.yaml의 db 이미지가 같은 태그인지 본다(DESIGN 8절).
 *
 * <p>Dependabot(docker-compose)이 compose.yaml만 올리고 시험 상수를 맞추는 것을 잊으면 이 시험이 CI에서 실패한다.
 */
class PostgresImageTagTest {

  private static final Path COMPOSE_FILE =
      Path.of("..", "compose.yaml").toAbsolutePath().normalize();
  private static final Pattern POSTGRES_IMAGE_LINE =
      Pattern.compile("^\\s*image:\\s*[\"']?(postgres:[^\\s\"']+)[\"']?\\s*$", Pattern.MULTILINE);

  @Test
  @DisplayName("시험용 Postgres 이미지 태그가 compose.yaml의 db 이미지 태그와 같다")
  void testDatabaseImageMatchesComposeDbImage() throws IOException {
    List<String> composeImages = postgresImagesIn(Files.readString(COMPOSE_FILE));

    assertThat(composeImages).as("%s의 postgres 이미지는 한 줄이어야 한다", COMPOSE_FILE).hasSize(1);
    assertThat(TestDatabase.IMAGE)
        .as("TestDatabase.IMAGE를 compose.yaml의 db 이미지 태그와 맞춘다")
        .isEqualTo(composeImages.get(0));
  }

  private static List<String> postgresImagesIn(String composeYaml) {
    Matcher matcher = POSTGRES_IMAGE_LINE.matcher(composeYaml);
    return matcher.results().map(result -> result.group(1)).toList();
  }
}
