import com.stripe.Stripe;
import com.stripe.model.Customer;
import java.util.Map;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Stripe.apiKey = "sk_test_a";
        Stripe.overrideApiBase(url);
        if (write) Customer.create(Map.<String, Object>of("name", "a"));
        else Customer.list(Map.<String, Object>of("limit", 1));
    }
}
