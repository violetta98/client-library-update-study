import java.net.URI;
import software.amazon.awssdk.auth.credentials.*;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        S3Client client = S3Client.builder().endpointOverride(URI.create(url)).region(Region.US_EAST_1)
            .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create("a", "b")))
            .serviceConfiguration(S3Configuration.builder().pathStyleAccessEnabled(true).build()).build();
        if (write) client.putObject(r -> r.bucket("b").key("k"), RequestBody.fromString("a"));
        else client.getObjectAsBytes(r -> r.bucket("b").key("k"));
    }
}
