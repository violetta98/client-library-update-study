import com.obs.services.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        ObsClient client = new ObsClient("a", "b", url);
        if (write) client.putObject("bucket", "k", new ByteArrayInputStream("a".getBytes()));
        else client.getObject("bucket", "k").getObjectContent().readAllBytes();
    }
}
