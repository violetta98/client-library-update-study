import io.ktor.client.*;
import io.ktor.client.request.*;
import io.ktor.client.statement.*;
import io.ktor.http.HttpMethod;
import kotlin.Unit;
import kotlin.coroutines.EmptyCoroutineContext;
import kotlinx.coroutines.BuildersKt;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpClient client = HttpClientJvmKt.HttpClient(config -> Unit.INSTANCE);
        HttpRequestBuilder request = new HttpRequestBuilder();
        HttpRequestKt.url(request, url + "/item");
        if (write) {
            request.setMethod(HttpMethod.Companion.getPost());
            request.setBody("{\"a\":1}");
        }
        HttpResponse response = (HttpResponse) BuildersKt.runBlocking(EmptyCoroutineContext.INSTANCE,
            (scope, next) -> new HttpStatement(request, client).execute(next));
        if (response.getStatus().getValue() >= 300) throw new Exception("HTTP " + response.getStatus());
    }
}
