import io.kubernetes.client.openapi.apis.CoreV1Api;
import io.kubernetes.client.openapi.models.*;
import io.kubernetes.client.util.Config;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        CoreV1Api client = new CoreV1Api(Config.fromUrl(url, false));
        V1Namespace namespace = new V1Namespace().metadata(new V1ObjectMeta().name("a"));
        if (write) client.createNamespace(namespace, null, null, null, null);
        else client.listNamespace(null, null, null, null, null, null, null, null, null, null, null);
    }
}
