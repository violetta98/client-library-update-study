import io.minio.*;
import java.io.ByteArrayInputStream;
import java.util.List;
import okhttp3.OkHttpClient;
import okhttp3.Protocol;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // OkHttp has no number of retries, only a switch; the protocol is the one of the default client.
        OkHttpClient http = new OkHttpClient.Builder().protocols(List.of(Protocol.HTTP_1_1)).retryOnConnectionFailure(RETRIES > 0).build();
        MinioClient client = new MinioClient(url, 0, "a", "b", "us-east-1", false, http);
        client.setTimeout(5000, 5000, 5000);
        if (write) client.putObject("bucket", "k", new ByteArrayInputStream("a".getBytes()), new PutObjectOptions(1, -1));
        else client.getObject("bucket", "k").readAllBytes();
    }
}
