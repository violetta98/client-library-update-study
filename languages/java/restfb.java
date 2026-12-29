import com.restfb.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        DefaultFacebookClient client = new DefaultFacebookClient("a", Version.LATEST);
        client.setFacebookEndpointUrls(new FacebookEndpoints() {
            public String getGraphEndpoint() { return url; }
        });
        if (write) client.publish("me/feed", String.class, Parameter.with("message", "a"));
        else client.fetchObject("me", String.class);
    }
}
