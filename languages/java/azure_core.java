import com.azure.core.http.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpRequest request = new HttpRequest(write ? HttpMethod.POST : HttpMethod.GET, url + "/item");
        if (write) request.setBody("{\"a\":1}");
        HttpResponse response = new HttpPipelineBuilder().build().send(request).block();
        response.getBodyAsString().block();
        if (response.getStatusCode() >= 300) throw new Exception("HTTP " + response.getStatusCode());
    }
}
