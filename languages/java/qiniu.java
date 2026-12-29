import com.qiniu.storage.*;
import com.qiniu.util.Auth;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        String host = url.substring("http://".length());
        Configuration config = new Configuration(new Region.Builder().rsHost(host).srcUpHost(host).accUpHost(host).build());
        config.useHttpsDomains = false;
        Auth auth = Auth.create("a", "b");
        if (write) new UploadManager(config).put("a".getBytes(), "k", auth.uploadToken("bucket"));
        else new BucketManager(auth, config).stat("bucket", "k");
    }
}
