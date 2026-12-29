import io.opentelemetry.exporter.otlp.http.trace.OtlpHttpSpanExporter;
import io.opentelemetry.exporter.otlp.http.trace.OtlpHttpSpanExporterBuilder;
import io.opentelemetry.sdk.common.CompletableResultCode;
import io.opentelemetry.sdk.common.export.RetryPolicy;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.data.SpanData;
import io.opentelemetry.sdk.trace.export.*;
import java.time.Duration;
import java.util.Collection;
import java.util.concurrent.CompletableFuture;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // The limit covers the call with all its retries. The policy counts all attempts and needs at least 2.
        OtlpHttpSpanExporterBuilder builder = OtlpHttpSpanExporter.builder().setEndpoint(url + "/v1/traces").setTimeout(Duration.ofSeconds(5));
        if (RETRIES > 0) builder.setRetryPolicy(RetryPolicy.getDefault().toBuilder().setMaxAttempts(RETRIES + 1).build());
        // 1.40.0 has no retries unless a policy is set and does not accept null; since 1.41.0 null turns them off.
        else if (!System.getProperty("java.class.path").contains("exporter-otlp-1.40.0.jar")) builder.setRetryPolicy(null);
        OtlpHttpSpanExporter client = builder.build();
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
