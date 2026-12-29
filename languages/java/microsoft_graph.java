import com.microsoft.graph.models.Group;
import com.microsoft.graph.serviceclient.GraphServiceClient;
import com.microsoft.kiota.authentication.AnonymousAuthenticationProvider;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        GraphServiceClient client = new GraphServiceClient(new AnonymousAuthenticationProvider());
        client.getRequestAdapter().setBaseUrl(url + "/v1.0");
        if (write) client.groups().post(new Group());
        else client.groups().get();
    }
}
