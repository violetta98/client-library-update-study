import com.auth0.client.mgmt.ManagementAPI;
import com.auth0.json.mgmt.roles.Role;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        ManagementAPI client = ManagementAPI.newBuilder(url, "a").build();
        Role role = new Role();
        role.setName("a");
        if (write) client.roles().create(role).execute();
        else client.roles().get("a").execute();
    }
}
