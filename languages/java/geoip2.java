import com.maxmind.geoip2.WebServiceClient;
import java.net.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        WebServiceClient client = new WebServiceClient.Builder(1, "a")
            .host(address.getHost()).port(address.getPort()).disableHttps().build();
        client.country(InetAddress.getByName("192.0.2.1"));
    }
}
