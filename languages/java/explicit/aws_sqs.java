import java.net.URI;
import java.time.Duration;
import software.amazon.awssdk.auth.credentials.*;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.sqs.SqsClient;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        SqsClient client = SqsClient.builder().endpointOverride(URI.create(url)).region(Region.US_EAST_1)
            .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create("a", "b")))
            // maxAttempts counts all attempts.
            .overrideConfiguration(o -> o.apiCallAttemptTimeout(Duration.ofSeconds(5)).retryStrategy(r -> r.maxAttempts(RETRIES + 1))).build();
        // The client checks a hash in the answer to SendMessage, and its format depends on the version.
        if (write) client.createQueue(r -> r.queueName("a"));
        else client.listQueues();
    }
}
