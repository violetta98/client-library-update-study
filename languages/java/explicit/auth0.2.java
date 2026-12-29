import com.auth0.client.mgmt.ManagementAPI;
import com.auth0.json.mgmt.roles.Role;
import com.auth0.net.client.DefaultHttpClient;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        ManagementAPI client = ManagementAPI.newBuilder(url, "a")
            .withHttpClient(DefaultHttpClient.newBuilder().withReadTimeout(5).withMaxRetries(RETRIES).build()).build();
        Role role = new Role();
        role.setName("a");
        if (write) client.roles().create(role).execute();
        else client.roles().get("a").execute();
    }
}
