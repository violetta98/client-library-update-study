import java.time.Duration;
import org.asynchttpclient.*;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        AsyncHttpClient client = Dsl.asyncHttpClient(Dsl.config().setReadTimeout(Duration.ofSeconds(5)).setMaxRequestRetry(RETRIES));
        BoundRequestBuilder request = write
            ? client.preparePost(url + "/item").setHeader("Content-Type", "application/json").setBody("{\"a\":1}")
            : client.prepareGet(url + "/item");
        Response response = request.execute().get();
        if (response.getStatusCode() >= 300) throw new Exception("HTTP " + response.getStatusCode());
    }
}
