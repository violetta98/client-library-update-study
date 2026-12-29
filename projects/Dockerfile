# Image for the tests of dependent projects. Build: docker build -t client-update-projects projects
FROM client-update-languages
RUN apt-get update && apt-get install -y --no-install-recommends git strace build-essential && rm -rf /var/lib/apt/lists/*
RUN npm install -g pnpm@9 yarn@1 semver@7
# Older projects do not compile with Java 21
COPY --from=eclipse-temurin:17-jdk /opt/java/openjdk /opt/java17
COPY --from=eclipse-temurin:11-jdk /opt/java/openjdk /opt/java11
COPY --from=eclipse-temurin:8-jdk /opt/java/openjdk /opt/java8
