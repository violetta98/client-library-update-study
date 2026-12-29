import com.maxmind.geoip2.WebServiceClient;
import java.net.*;
import java.time.Duration;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        WebServiceClient client = new WebServiceClient.Builder(1, "a")
            .host(address.getHost()).port(address.getPort()).disableHttps()
            .requestTimeout(Duration.ofSeconds(5)).maxRetries(RETRIES).build();
        client.country(InetAddress.getByName("192.0.2.1"));
    }
}
