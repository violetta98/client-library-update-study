import com.mailjet.client.*;
import com.mailjet.client.resource.*;
import java.time.Duration;
import okhttp3.OkHttpClient;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // OkHttp has no number of retries, only a switch.
        OkHttpClient http = new OkHttpClient.Builder().readTimeout(Duration.ofSeconds(5)).retryOnConnectionFailure(RETRIES > 0).build();
        MailjetClient client = new MailjetClient(ClientOptions.builder().baseUrl(url).apiKey("a").apiSecretKey("b").okHttpClient(http).build());
        MailjetResponse response = write
            ? client.post(new MailjetRequest(Contact.resource).property(Contact.EMAIL, "a@example.com"))
            : client.get(new MailjetRequest(Contact.resource));
        if (response.getStatus() >= 300) throw new Exception("HTTP " + response.getStatus());
    }
}
