import com.auth0.client.mgmt.ManagementAPI;
import com.auth0.json.mgmt.Role;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        ManagementAPI client = new ManagementAPI(url, "a");
        Role role = new Role();
        role.setName("a");
        if (write) client.roles().create(role).execute();
        else client.roles().get("a").execute();
    }
}
