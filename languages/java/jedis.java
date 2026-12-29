import java.net.URI;
import redis.clients.jedis.Jedis;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        try (Jedis client = new Jedis(address.getHost(), address.getPort())) {
            if (write) client.incr("a");
            else client.get("a");
        }
    }
}
