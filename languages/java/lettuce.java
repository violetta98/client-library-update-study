import io.lettuce.core.RedisClient;
import io.lettuce.core.api.sync.RedisCommands;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        RedisCommands<String, String> client = RedisClient.create(url.replace("http", "redis")).connect().sync();
        if (write) client.incr("a");
        else client.get("a");
    }
}
