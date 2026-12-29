import java.util.List;
import zipkin2.reporter.okhttp3.OkHttpSender;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OkHttpSender.create(url + "/api/v2/spans").sendSpans(List.of("{}".getBytes())).execute();
    }
}
