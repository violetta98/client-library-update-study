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
        MinioClient client = MinioClient.builder().endpoint(url).credentials("a", "b").region("us-east-1").httpClient(http).build();
        client.setTimeout(5000, 5000, 5000);
        if (write) client.putObject(PutObjectArgs.builder().bucket("bucket").object("k")
            .stream(new ByteArrayInputStream("a".getBytes()), 1L, -1L).build());
        else client.getObject(GetObjectArgs.builder().bucket("bucket").object("k").build()).readAllBytes();
    }
}
