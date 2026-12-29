import io.fabric8.kubernetes.api.model.Namespace;
import io.fabric8.kubernetes.api.model.NamespaceBuilder;
import io.fabric8.kubernetes.client.*;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        KubernetesClient client = new KubernetesClientBuilder().withConfig(new ConfigBuilder().withMasterUrl(url).withNoProxy("127.0.0.1")
            .withRequestTimeout(5000).withRequestRetryBackoffLimit(RETRIES).build()).build();
        Namespace namespace = new NamespaceBuilder().withNewMetadata().withName("a").endMetadata().build();
        if (write) client.namespaces().resource(namespace).create();
        else client.namespaces().list();
    }
}
