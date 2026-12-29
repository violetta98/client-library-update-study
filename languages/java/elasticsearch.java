import co.elastic.clients.elasticsearch.ElasticsearchClient;
import java.util.Map;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        ElasticsearchClient client = ElasticsearchClient.of(b -> b.host(url));
        if (write) client.index(r -> r.index("a").document(Map.of("a", 1)));
        else client.get(r -> r.index("a").id("1"), Map.class);
    }
}
