import io.opentelemetry.exporter.otlp.http.trace.OtlpHttpSpanExporter;
import io.opentelemetry.sdk.common.CompletableResultCode;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.data.SpanData;
import io.opentelemetry.sdk.trace.export.*;
import java.util.Collection;
import java.util.concurrent.CompletableFuture;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OtlpHttpSpanExporter client = OtlpHttpSpanExporter.builder().setEndpoint(url + "/v1/traces").build();
        CompletableFuture<Boolean> done = new CompletableFuture<>();
        // The SDK does not report the result of an export, so it is taken here.
        SpanExporter watched = new SpanExporter() {
            public CompletableResultCode export(Collection<SpanData> spans) {
                CompletableResultCode result = client.export(spans);
                return result.whenComplete(() -> done.complete(result.isSuccess()));
            }
            public CompletableResultCode flush() { return client.flush(); }
            public CompletableResultCode shutdown() { return client.shutdown(); }
        };
        SdkTracerProvider provider = SdkTracerProvider.builder().addSpanProcessor(SimpleSpanProcessor.create(watched)).build();
        provider.get("t").spanBuilder("a").startSpan().end();
        if (!done.get()) throw new Exception("export failed");
    }
}
