import feign.*;

class Adapter {
    interface Api {
        @RequestLine("GET /item")
        String read();

        @RequestLine("POST /item")
        @Headers("Content-Type: application/json")
        String write(String body);
    }

    static void call(String url, boolean write) throws Exception {
        Api client = Feign.builder().target(Api.class, url);
        if (write) client.write("{\"a\":1}");
        else client.read();
    }
}
