import java.net.URI;
import java.util.Map;
import org.springframework.vault.authentication.TokenAuthentication;
import org.springframework.vault.client.VaultEndpoint;
import org.springframework.vault.core.VaultTemplate;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        VaultTemplate client = new VaultTemplate(VaultEndpoint.from(URI.create(url)), new TokenAuthentication("a"));
        if (write) client.write("secret/a", Map.of("a", "b"));
        else client.read("secret/a");
    }
}
