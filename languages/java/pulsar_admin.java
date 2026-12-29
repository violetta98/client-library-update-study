import org.apache.pulsar.client.admin.PulsarAdmin;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        PulsarAdmin client = PulsarAdmin.builder().serviceHttpUrl(url).build();
        if (write) client.namespaces().createNamespace("a/b");
        else client.tenants().getTenants();
    }
}
