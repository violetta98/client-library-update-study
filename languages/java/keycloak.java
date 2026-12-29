import org.keycloak.admin.client.Keycloak;
import org.keycloak.representations.idm.RealmRepresentation;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        // The client first asks for a token; that request is not measured.
        Keycloak client = Keycloak.getInstance(url, "master", "a", "b", "admin-cli");
        if (write) {
            RealmRepresentation realm = new RealmRepresentation();
            realm.setRealm("a");
            client.realms().create(realm);
        } else {
            client.realms().findAll();
        }
    }
}
