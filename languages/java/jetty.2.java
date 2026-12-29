import org.eclipse.jetty.client.HttpClient;
import org.eclipse.jetty.client.api.ContentResponse;
import org.eclipse.jetty.client.util.StringRequestContent;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpClient client = new HttpClient();
        client.start();
        ContentResponse response = write
            ? client.POST(url + "/item").body(new StringRequestContent("application/json", "{\"a\":1}")).send()
            : client.GET(url + "/item");
        if (response.getStatus() >= 300) throw new Exception("HTTP " + response.getStatus());
    }
}
