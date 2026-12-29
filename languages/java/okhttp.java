import okhttp3.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Request.Builder request = new Request.Builder().url(url + "/item");
        if (write) request.post(RequestBody.create(MediaType.parse("application/json"), "{\"a\":1}"));
        try (Response response = new OkHttpClient().newCall(request.build()).execute()) {
            response.body().string();
            if (!response.isSuccessful()) throw new Exception("HTTP " + response.code());
        }
    }
}
