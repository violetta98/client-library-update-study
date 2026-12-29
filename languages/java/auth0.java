import com.auth0.client.mgmt.ManagementApi;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        ManagementApi client = ManagementApi.builder().url(url).token("a").build();
        if (write) client.roles().create(com.auth0.client.mgmt.types.CreateRoleRequestContent.builder().name("a").build());
        else client.roles().get("a");
    }
}
