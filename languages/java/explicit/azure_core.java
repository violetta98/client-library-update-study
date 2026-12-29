import com.azure.core.http.*;
import com.azure.core.http.netty.NettyAsyncHttpClientBuilder;
import com.azure.core.http.policy.ExponentialBackoff;
import com.azure.core.http.policy.RetryPolicy;
import java.time.Duration;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        HttpRequest request = new HttpRequest(write ? HttpMethod.POST : HttpMethod.GET, url + "/item");
        if (write) request.setBody("{\"a\":1}");
        reactor.netty.http.client.HttpClient netty = reactor.netty.http.client.HttpClient.create();
        if (RETRIES == 0) netty = netty.disableRetry(true);
        HttpClient http = new NettyAsyncHttpClientBuilder(netty).responseTimeout(Duration.ofSeconds(5)).build();
        // The pipeline is empty by default; the retry policy is added with its default waits.
        RetryPolicy retry = new RetryPolicy(new ExponentialBackoff(RETRIES, Duration.ofMillis(800), Duration.ofSeconds(8)));
        HttpResponse response = new HttpPipelineBuilder().policies(retry).httpClient(http).build().send(request).block();
        response.getBodyAsString().block();
        if (response.getStatusCode() >= 300) throw new Exception("HTTP " + response.getStatusCode());
    }
}
