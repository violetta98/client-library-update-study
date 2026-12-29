import com.braintreegateway.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        BraintreeGateway client = new BraintreeGateway(new Environment(url, url, new String[0], "local"), "m", "a", "b");
        if (write) client.customer().create(new CustomerRequest().firstName("a"));
        else client.customer().find("1");
    }
}
