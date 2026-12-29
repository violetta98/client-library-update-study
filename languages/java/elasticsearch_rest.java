import org.apache.http.HttpHost;
import org.elasticsearch.client.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        RestClient client = RestClient.builder(HttpHost.create(url)).build();
        Request request = write ? new Request("POST", "/a/_doc") : new Request("GET", "/a/_doc/1");
        if (write) request.setJsonEntity("{\"a\":1}");
        client.performRequest(request);
    }
}
