import org.kohsuke.github.*;
import org.kohsuke.github.extras.ImpatientHttpConnector;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpConnector http = new ImpatientHttpConnector(HttpConnector.DEFAULT, ImpatientHttpConnector.CONNECT_TIMEOUT, 5000);
        GitHub client = new GitHubBuilder().withEndpoint(url).withOAuthToken("a", "a").withConnector(http).build();
        if (write) client.createGist().file("a", "b").create();
        else client.getUser("a");
    }
}
