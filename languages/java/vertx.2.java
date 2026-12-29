import io.vertx.core.*;
import io.vertx.core.buffer.Buffer;
import io.vertx.ext.web.client.*;
import java.util.concurrent.CompletableFuture;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        WebClient client = WebClient.create(Vertx.vertx());
        CompletableFuture<HttpResponse<Buffer>> done = new CompletableFuture<>();
        Handler<AsyncResult<HttpResponse<Buffer>>> handler = result -> {
            if (result.succeeded()) done.complete(result.result());
            else done.completeExceptionally(result.cause());
        };
        if (write) client.postAbs(url + "/item").sendBuffer(Buffer.buffer("{\"a\":1}"), handler);
        else client.getAbs(url + "/item").send(handler);
        if (done.get().statusCode() >= 300) throw new Exception("HTTP " + done.get().statusCode());
    }
}
