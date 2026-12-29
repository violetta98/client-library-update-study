import org.web3j.protocol.Web3j;
import org.web3j.protocol.core.Response;
import org.web3j.protocol.http.HttpService;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Web3j client = Web3j.build(new HttpService(url));
        Response<?> response = write ? client.ethSendRawTransaction("0x0").send() : client.ethBlockNumber().send();
        if (response.hasError()) throw new Exception(response.getError().getMessage());
    }
}
