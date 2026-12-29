import org.gitlab4j.api.GitLabApi;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        GitLabApi client = new GitLabApi(url, "a");
        if (write) client.getProjectApi().createProject("a");
        else client.getUserApi().getCurrentUser();
    }
}
