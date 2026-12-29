import org.asynchttpclient.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        AsyncHttpClient client = Dsl.asyncHttpClient();
        BoundRequestBuilder request = write
            ? client.preparePost(url + "/item").setHeader("Content-Type", "application/json").setBody("{\"a\":1}")
            : client.prepareGet(url + "/item");
        Response response = request.execute().get();
        if (response.getStatusCode() >= 300) throw new Exception("HTTP " + response.getStatusCode());
    }
}
