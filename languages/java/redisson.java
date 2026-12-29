import org.redisson.Redisson;
import org.redisson.api.RedissonClient;
import org.redisson.client.codec.StringCodec;
import org.redisson.config.Config;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Config config = new Config();
        config.useSingleServer().setAddress(url.replace("http", "redis"));
        RedissonClient client = Redisson.create(config);
        if (write) client.getAtomicLong("a").incrementAndGet();
        else client.getBucket("a", StringCodec.INSTANCE).get();
    }
}
