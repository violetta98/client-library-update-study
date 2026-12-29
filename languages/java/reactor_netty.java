import reactor.core.publisher.Mono;
import reactor.netty.ByteBufFlux;
import reactor.netty.http.client.HttpClient;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpClient client = HttpClient.create();
        HttpClient.ResponseReceiver<?> request = write
            ? client.post().uri(url + "/item").send(ByteBufFlux.fromString(Mono.just("{\"a\":1}")))
            : client.get().uri(url + "/item");
        int status = request.responseSingle((response, body) -> body.asString().thenReturn(response.status().code())).block();
        if (status >= 300) throw new Exception("HTTP " + status);
    }
}
