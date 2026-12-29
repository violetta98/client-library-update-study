import io.micronaut.http.HttpRequest;
import io.micronaut.http.client.*;
import java.net.URL;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        BlockingHttpClient client = HttpClient.create(new URL(url)).toBlocking();
        if (write) client.retrieve(HttpRequest.POST("/item", "{\"a\":1}"), String.class);
        else client.retrieve(HttpRequest.GET("/item"), String.class);
    }
}
