import co.elastic.clients.elasticsearch.ElasticsearchClient;
import co.elastic.clients.json.jackson.JacksonJsonpMapper;
import co.elastic.clients.transport.rest_client.RestClientTransport;
import java.util.Map;
import org.apache.http.HttpHost;
import org.elasticsearch.client.RestClient;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        RestClient rest = RestClient.builder(HttpHost.create(url)).setRequestConfigCallback(r -> r.setSocketTimeout(5000)).build();
        ElasticsearchClient client = new ElasticsearchClient(new RestClientTransport(rest, new JacksonJsonpMapper()));
        if (write) client.index(r -> r.index("a").document(Map.of("a", 1)));
        else client.get(r -> r.index("a").id("1"), Map.class);
    }
}
