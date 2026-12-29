import com.auth0.client.mgmt.ManagementApi;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        ManagementApi client = ManagementApi.builder().url(url).token("a")
            .timeout(5).maxRetries(RETRIES).build();
        if (write) client.roles().create(com.auth0.client.mgmt.types.CreateRoleRequestContent.builder().name("a").build());
        else client.roles().get("a");
    }
}
