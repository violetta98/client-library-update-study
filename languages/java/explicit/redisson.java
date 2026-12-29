import org.redisson.Redisson;
import org.redisson.api.RedissonClient;
import org.redisson.client.codec.StringCodec;
import org.redisson.config.Config;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        Config config = new Config();
        config.useSingleServer().setAddress(url.replace("http", "redis")).setTimeout(5000).setRetryAttempts(RETRIES);
        RedissonClient client = Redisson.create(config);
        if (write) client.getAtomicLong("a").incrementAndGet();
        else client.getBucket("a", StringCodec.INSTANCE).get();
    }
}
