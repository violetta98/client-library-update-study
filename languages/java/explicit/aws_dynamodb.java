import java.net.URI;
import java.time.Duration;
import java.util.Map;
import software.amazon.awssdk.auth.credentials.*;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.dynamodb.DynamoDbClient;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // maxAttempts counts all attempts.
        DynamoDbClient client = DynamoDbClient.builder().endpointOverride(URI.create(url)).region(Region.US_EAST_1)
            .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create("a", "b")))
            .overrideConfiguration(o -> o.apiCallAttemptTimeout(Duration.ofSeconds(5)).retryStrategy(r -> r.maxAttempts(RETRIES + 1))).build();
        Map<String, AttributeValue> item = Map.of("id", AttributeValue.builder().s("1").build());
        if (write) client.putItem(r -> r.tableName("a").item(item));
        else client.getItem(r -> r.tableName("a").key(item));
    }
}
