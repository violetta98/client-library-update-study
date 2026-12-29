import org.apache.cxf.jaxrs.client.WebClient;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        WebClient client = WebClient.create(url).path("item");
        WebClient.getConfig(client).getHttpConduit().getClient().setReceiveTimeout(5000);
        if (write) client.type("application/json").post("{\"a\":1}", String.class);
        else client.get(String.class);
    }
}
