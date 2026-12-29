import com.qiniu.common.Constants;
import com.qiniu.storage.*;
import com.qiniu.util.Auth;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        String host = url.substring("http://".length());
        Configuration config = new Configuration(new Region.Builder().rsHost(host).srcUpHost(host).accUpHost(host).build());
        config.useHttpsDomains = false;
        config.readTimeout = 5;
        config.retryMax = Constants.VERSION.equals("7.13.1") ? RETRIES + 1 : RETRIES;  // all attempts until 7.13.1, retries since 7.14.0
        Auth auth = Auth.create("a", "b");
        if (write) new UploadManager(config).put("a".getBytes(), "k", auth.uploadToken("bucket"));
        else new BucketManager(auth, config).stat("bucket", "k");
    }
}
