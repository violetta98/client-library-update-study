import org.kohsuke.github.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        GitHub client = new GitHubBuilder().withEndpoint(url).withOAuthToken("a", "a").build();
        if (write) client.createGist().file("a", "b").create();
        else client.getUser("a");
    }
}
