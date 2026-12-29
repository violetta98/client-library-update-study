import com.restfb.*;
import java.net.http.HttpRequest;
import java.time.Duration;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        DefaultWebRequestor web = new DefaultWebRequestor() {
            @Override
            protected void customizeRequest(HttpRequest.Builder builder, Request request, HttpMethod method) {
                builder.timeout(Duration.ofSeconds(5));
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
