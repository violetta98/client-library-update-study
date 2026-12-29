"""The limits, written into a copy of each Java project: java_edit.py PROJECT FOLDER. The result is saved as java_PROJECT.patch."""
import sys
from pathlib import Path

EDITS = {
    # A write: no retries. The policy of the project (retries without end for throttling, 10 for the rest) is shared by all calls of this client.
    "data-prepper": ("data-prepper-plugins/dynamodb-source-coordination-store/src/main/java/org/opensearch/dataprepper/plugins/sourcecoordinator/dynamodb/DynamoDbClientFactory.java", [
        ("    /**\n     * Set to infinite retries for ProvisionedThroughputExceededException.\n"
         "     * All other retryable exceptions will retry 10 times due to {@link DdbClientCustomRetryCondition}\n     */\n"
         "    private static final int DYNAMO_CLIENT_RETRIES = Integer.MAX_VALUE;\n",
         "    private static final int DYNAMO_CLIENT_RETRIES = 0;\n"
         "    private static final Duration DYNAMO_CLIENT_ATTEMPT_TIMEOUT = Duration.ofSeconds(5);\n"),
        ("                .retryPolicy(retryPolicy)\n",
         "                .retryPolicy(retryPolicy)\n                .apiCallAttemptTimeout(DYNAMO_CLIENT_ATTEMPT_TIMEOUT)\n")]),
    # The only way to a time limit is an own RESTEasy client; the other lines repeat what Keycloak.getInstance() sets by default.
    "keycloak-config-cli": ("src/main/java/de/adorsys/keycloak/config/service/KeycloakProvider.java", [
        ("import org.apache.http.client.utils.URIBuilder;\nimport org.keycloak.admin.client.Keycloak;\n",
         "import org.apache.http.client.utils.URIBuilder;\nimport org.jboss.resteasy.client.jaxrs.ResteasyClientBuilder;\n"
         "import org.keycloak.admin.client.JacksonProvider;\nimport org.keycloak.admin.client.Keycloak;\nimport org.keycloak.admin.client.KeycloakBuilder;\n"),
        ("import java.net.URISyntaxException;\n", "import java.net.URISyntaxException;\nimport java.util.concurrent.TimeUnit;\n"),
        ("        return Keycloak.getInstance(\n                buildUri(properties.getUrl()),\n                properties.getRealm(),\n"
         "                properties.getUser(),\n                properties.getPassword(),\n                properties.getClientId(),\n"
         "                null,\n                null,\n                null,\n                !properties.getSslVerify(),\n                null\n        );\n",
         "        ResteasyClientBuilder clientBuilder = new ResteasyClientBuilder()\n"
         "                .connectTimeout(5, TimeUnit.SECONDS)\n"
         "                .readTimeout(5, TimeUnit.SECONDS)\n"
         "                .connectionPoolSize(10)\n"
         "                .register(JacksonProvider.class, 100);\n"
         "        if (!properties.getSslVerify()) {\n"
         "            clientBuilder.disableTrustManager();\n"
         "        }\n"
         "        return KeycloakBuilder.builder()\n"
         "                .serverUrl(buildUri(properties.getUrl()))\n"
         "                .realm(properties.getRealm())\n"
         "                .username(properties.getUser())\n"
         "                .password(properties.getPassword())\n"
         "                .clientId(properties.getClientId())\n"
         "                .resteasyClient(clientBuilder.build())\n"
         "                .build();\n")]),
    "evomaster": ("client-java/controller/src/main/java/org/evomaster/client/java/controller/redis/RedisClient.java", [
        ('"redis://" + host + ":" + port)', '"redis://" + host + ":" + port + "?timeout=5s")')]),
    # networkTimeout (ms) and queryTimeout (s) are the documented limits of the driver; it has none for the wait of one attempt and none for the number of retries.
    "ontop": ("engine/system/sql/core/src/main/java/it/unibz/inf/ontop/answering/connection/pool/impl/TomcatConnectionPool.java", [
        ("        poolProperties.setJmxEnabled(true);\n",
         "        poolProperties.setJmxEnabled(true);\n"
         '        if (settings.getJdbcDriver().contains("snowflake"))\n'
         '            poolProperties.setConnectionProperties("networkTimeout=5000;queryTimeout=5");\n')]),
}


def main():
    name, edits = EDITS[sys.argv[1]]
    path = Path(sys.argv[2]) / name
    text = path.read_text()
    for before, after in edits:
        assert text.count(before) == 1, before
        text = text.replace(before, after)
    path.write_text(text)
    print(name)


if __name__ == "__main__":
    main()
