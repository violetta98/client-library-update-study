/** WebFuzzing/evomaster: compute the distance of one GET command to the keys in Redis. */
import java.net.URI;
import org.evomaster.client.java.controller.internal.db.redis.RedisHandler;
import org.evomaster.client.java.controller.redis.RedisClient;
import org.evomaster.client.java.instrumentation.RedisCommand;

class EvoMaster {
    public static void main(String[] args) {
        URI address = URI.create(System.getenv("SERVICE_URL"));
        RedisHandler handler = new RedisHandler();
        handler.setRedisClient(new RedisClient(address.getHost(), address.getPort()));
        handler.handle(new RedisCommand(RedisCommand.RedisCommandType.GET, new String[]{"key<b>"}, true, 1));
        handler.getEvaluatedRedisCommands();
        System.exit(0);
    }
}
