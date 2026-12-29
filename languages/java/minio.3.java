import io.minio.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        MinioClient client = new MinioClient(url, "a", "b", "us-east-1");
        if (write) client.putObject("bucket", "k", new ByteArrayInputStream("a".getBytes()), 1L, null, null, "text/plain");
        else client.getObject("bucket", "k").readAllBytes();
    }
}
