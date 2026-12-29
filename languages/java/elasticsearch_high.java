import java.util.Map;
import org.apache.http.HttpHost;
import org.elasticsearch.action.get.GetRequest;
import org.elasticsearch.action.index.IndexRequest;
import org.elasticsearch.client.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        RestHighLevelClient client = new RestHighLevelClient(RestClient.builder(HttpHost.create(url)));
        if (write) client.index(new IndexRequest("a").source(Map.of("a", 1)), RequestOptions.DEFAULT);
        else client.get(new GetRequest("a", "1"), RequestOptions.DEFAULT);
    }
}
