import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.json.jackson.JacksonJsonpMapper;
import co.elastic.clients.transport.rest5_client.Rest5ClientTransport;
import co.elastic.clients.transport.rest5_client.low_level.Rest5Client;
import java.net.URI;
import java.util.Map;
import org.apache.hc.client5.http.impl.DefaultHttpRequestRetryStrategy;
import org.apache.hc.core5.util.TimeValue;
import org.apache.hc.core5.util.Timeout;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // Rest5Client has no retry option; its Apache client by default retries 429 and 503 once after 1 s.
        Rest5Client rest = Rest5Client.builder(URI.create(url))
            .setRequestConfigCallback(r -> r.setResponseTimeout(Timeout.ofSeconds(5)))
            .setHttpClientConfigCallback(h -> h.setRetryStrategy(new DefaultHttpRequestRetryStrategy(RETRIES, TimeValue.ofSeconds(1)))).build();
        ElasticsearchClient client = new ElasticsearchClient(new Rest5ClientTransport(rest, new JacksonJsonpMapper()));
        if (write) client.index(r -> r.index("a").document(Map.of("a", 1)));
        else client.get(r -> r.index("a").id("1"), Map.class);
    }
}
