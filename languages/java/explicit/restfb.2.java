import com.restfb.*;
import java.net.HttpURLConnection;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        DefaultWebRequestor web = new DefaultWebRequestor() {
            @Override
            protected void customizeConnection(HttpURLConnection connection) {
                connection.setReadTimeout(5000);
            }
        };
        DefaultFacebookClient client = new DefaultFacebookClient("a", web, new DefaultJsonMapper(), Version.LATEST);
        client.setFacebookEndpointUrls(new FacebookEndpoints() {
            public String getGraphEndpoint() { return url; }
        });
        if (write) client.publish("me/feed", String.class, Parameter.with("message", "a"));
        else client.fetchObject("me", String.class);
    }
}
