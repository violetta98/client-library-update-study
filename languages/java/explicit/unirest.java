import kong.unirest.core.*;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        Unirest.config().requestTimeout(5000);
        Unirest.config().retryAfter(RETRIES > 0, RETRIES + 1);  // counts all attempts; off by default
        HttpResponse<String> response = write
            ? Unirest.post(url + "/item").header("Content-Type", "application/json").body("{\"a\":1}").asString()
            : Unirest.get(url + "/item").asString();
        if (!response.isSuccess()) throw new Exception("HTTP " + response.getStatus());
    }
}
