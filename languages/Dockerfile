# The image of the Python study plus Node.js, Java and Go. Build after ../Dockerfile.
FROM client-update-study
COPY --from=node:22-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm
COPY --from=eclipse-temurin:21-jdk /opt/java/openjdk /opt/java
COPY --from=maven:3.9-eclipse-temurin-25 /usr/share/maven /opt/maven
COPY --from=golang:1.27.3-bookworm /usr/local/go /usr/local/go
ENV JAVA_HOME=/opt/java GOTOOLCHAIN=local GOFLAGS=-mod=mod CGO_ENABLED=0 \
    PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:/opt/java/bin:/opt/maven/bin:/usr/local/go/bin
