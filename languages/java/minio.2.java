import io.minio.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        MinioClient client = new MinioClient(url, "a", "b", "us-east-1");
        if (write) client.putObject("bucket", "k", new ByteArrayInputStream("a".getBytes()), new PutObjectOptions(1, -1));
        else client.getObject("bucket", "k").readAllBytes();
    }
}
