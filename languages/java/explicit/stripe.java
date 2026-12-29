import com.stripe.Stripe;
import com.stripe.model.Customer;
import java.util.Map;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        Stripe.apiKey = "sk_test_a";
        Stripe.overrideApiBase(url);
        Stripe.setReadTimeout(5000);
        Stripe.setMaxNetworkRetries(RETRIES);
        if (write) Customer.create(Map.<String, Object>of("name", "a"));
        else Customer.list(Map.<String, Object>of("limit", 1));
    }
}
