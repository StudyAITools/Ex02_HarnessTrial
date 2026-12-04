# toolchain: 호스트에 JDK 없이 빌드·시험할 때 scripts/backend.sh가 쓰는 단계(DESIGN 4절).
# 이미지 태그는 이 파일 한 곳에만 둔다. Dependabot이 올리면 시험 도구 이미지도 같이 올라간다.
FROM eclipse-temurin:24.0.2_12-jdk-noble AS toolchain
WORKDIR /workspace

# build: 앱 jar를 만든다(compose 이미지용).
FROM toolchain AS build
COPY gradlew settings.gradle.kts build.gradle.kts ./
COPY gradle ./gradle
COPY config ./config
COPY src ./src
RUN ./gradlew --no-daemon bootJar -x test

# runtime: compose의 backend 서비스.
FROM eclipse-temurin:24.0.2_12-jre-noble AS runtime
WORKDIR /app
RUN useradd --system --uid 10001 app
COPY --from=build /workspace/build/libs/app.jar ./app.jar
USER app
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
