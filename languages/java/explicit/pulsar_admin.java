import java.util.concurrent.TimeUnit;
import org.apache.pulsar.client.admin.PulsarAdmin;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        PulsarAdmin client = PulsarAdmin.builder().serviceHttpUrl(url).readTimeout(5, TimeUnit.SECONDS).build();
        if (write) client.namespaces().createNamespace("a/b");
        else client.tenants().getTenants();
    }
}
