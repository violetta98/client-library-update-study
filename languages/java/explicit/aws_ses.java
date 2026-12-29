import java.net.URI;
import java.time.Duration;
import software.amazon.awssdk.auth.credentials.*;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.ses.SesClient;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        SesClient client = SesClient.builder().endpointOverride(URI.create(url)).region(Region.US_EAST_1)
            .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create("a", "b")))
            // maxAttempts counts all attempts.
            .overrideConfiguration(o -> o.apiCallAttemptTimeout(Duration.ofSeconds(5)).retryStrategy(r -> r.maxAttempts(RETRIES + 1))).build();
        if (write) client.sendEmail(r -> r.source("a@example.com").destination(d -> d.toAddresses("b@example.com"))
            .message(m -> m.subject(s -> s.data("a")).body(b -> b.text(t -> t.data("a")))));
        else client.listIdentities();
    }
}
