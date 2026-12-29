import java.time.Duration;
import reactor.core.publisher.Mono;
import reactor.netty.ByteBufFlux;
import reactor.netty.http.client.HttpClient;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        HttpClient client = HttpClient.create().responseTimeout(Duration.ofSeconds(5));
        if (RETRIES == 0) client = client.disableRetry(true);  // there is no number, only this switch
        HttpClient.ResponseReceiver<?> request = write
            ? client.post().uri(url + "/item").send(ByteBufFlux.fromString(Mono.just("{\"a\":1}")))
            : client.get().uri(url + "/item");
        int status = request.responseSingle((response, body) -> body.asString().thenReturn(response.status().code())).block();
        if (status >= 300) throw new Exception("HTTP " + status);
    }
}
