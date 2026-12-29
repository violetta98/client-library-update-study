import kong.unirest.core.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpResponse<String> response = write
            ? Unirest.post(url + "/item").header("Content-Type", "application/json").body("{\"a\":1}").asString()
            : Unirest.get(url + "/item").asString();
        if (!response.isSuccess()) throw new Exception("HTTP " + response.getStatus());
    }
}
