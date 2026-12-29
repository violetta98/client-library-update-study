import com.azure.storage.blob.*;
import com.azure.storage.common.policy.*;
import java.io.ByteArrayInputStream;
import java.time.Duration;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // The second argument counts all attempts.
        RequestRetryOptions retry = new RequestRetryOptions(RetryPolicyType.EXPONENTIAL, RETRIES + 1, Duration.ofSeconds(5), null, null, null);
        BlobContainerClient client = new BlobServiceClientBuilder()
            .connectionString("DefaultEndpointsProtocol=http;AccountName=a;AccountKey=YQ==;BlobEndpoint=" + url + "/a;")
            .retryOptions(retry).buildClient().getBlobContainerClient("c");
        if (write) client.getBlobClient("b").getBlockBlobClient().upload(new ByteArrayInputStream("a".getBytes()), 1, true);
        else client.getProperties();
    }
}
