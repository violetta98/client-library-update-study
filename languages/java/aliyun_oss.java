import com.aliyun.oss.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OSS client = new OSSClientBuilder().build(url, "a", "b");
        if (write) client.putObject("bucket", "k", new ByteArrayInputStream("a".getBytes()));
        else client.getObject("bucket", "k").getObjectContent().readAllBytes();
    }
}
