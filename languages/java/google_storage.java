import com.google.cloud.NoCredentials;
import com.google.cloud.storage.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Storage client = StorageOptions.newBuilder().setHost(url).setProjectId("p")
            .setCredentials(NoCredentials.getInstance()).build().getService();
        if (write) client.create(BucketInfo.of("b"));
        else client.get("b");
    }
}
