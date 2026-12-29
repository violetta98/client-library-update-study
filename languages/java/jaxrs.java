import jakarta.ws.rs.client.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Invocation.Builder request = ClientBuilder.newClient().target(url).path("item").request();
        if (write) request.post(Entity.json("{\"a\":1}"), String.class);
        else request.get(String.class);
    }
}
