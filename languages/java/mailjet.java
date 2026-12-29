import com.mailjet.client.*;
import com.mailjet.client.resource.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        MailjetClient client = new MailjetClient(ClientOptions.builder().baseUrl(url).apiKey("a").apiSecretKey("b").build());
        MailjetResponse response = write
            ? client.post(new MailjetRequest(Contact.resource).property(Contact.EMAIL, "a@example.com"))
            : client.get(new MailjetRequest(Contact.resource));
        if (response.getStatus() >= 300) throw new Exception("HTTP " + response.getStatus());
    }
}
