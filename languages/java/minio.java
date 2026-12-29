import io.minio.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        MinioClient client = MinioClient.builder().endpoint(url).credentials("a", "b").region("us-east-1").build();
        if (write) client.putObject(PutObjectArgs.builder().bucket("bucket").object("k")
            .stream(new ByteArrayInputStream("a".getBytes()), 1L, -1L).build());
        else client.getObject(GetObjectArgs.builder().bucket("bucket").object("k").build()).readAllBytes();
    }
}
