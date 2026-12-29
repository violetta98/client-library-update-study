import com.google.api.client.http.*;
import com.google.api.client.http.javanet.NetHttpTransport;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpRequestFactory client = new NetHttpTransport().createRequestFactory();
        GenericUrl address = new GenericUrl(url + "/item");
        HttpRequest request = write
            ? client.buildPostRequest(address, ByteArrayContent.fromString("application/json", "{\"a\":1}"))
            : client.buildGetRequest(address);
        request.execute().parseAsString();
    }
}
