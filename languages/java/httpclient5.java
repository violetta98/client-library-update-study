import org.apache.hc.client5.http.classic.methods.*;
import org.apache.hc.client5.http.impl.classic.*;
import org.apache.hc.core5.http.ContentType;
import org.apache.hc.core5.http.io.entity.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpUriRequestBase request = write ? new HttpPost(url + "/item") : new HttpGet(url + "/item");
        if (write) request.setEntity(new StringEntity("{\"a\":1}", ContentType.APPLICATION_JSON));
        try (CloseableHttpClient client = HttpClients.createDefault()) {
            int status = client.execute(request, response -> {
                EntityUtils.consume(response.getEntity());
                return response.getCode();
            });
            if (status >= 300) throw new Exception("HTTP " + status);
        }
    }
}
