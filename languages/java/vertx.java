import io.vertx.core.Vertx;
import io.vertx.core.buffer.Buffer;
import io.vertx.ext.web.client.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        WebClient client = WebClient.create(Vertx.vertx());
        HttpResponse<Buffer> response = (write
            ? client.postAbs(url + "/item").sendBuffer(Buffer.buffer("{\"a\":1}"))
            : client.getAbs(url + "/item").send()).toCompletionStage().toCompletableFuture().get();
        if (response.statusCode() >= 300) throw new Exception("HTTP " + response.statusCode());
    }
}
