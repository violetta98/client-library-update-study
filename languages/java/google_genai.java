import com.google.genai.Client;
import com.google.genai.types.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Client client = Client.builder().apiKey("a").httpOptions(HttpOptions.builder().baseUrl(url).build()).build();
        if (write) client.models.generateContent("m", "a", null);
        else client.models.get("m", null);
    }
}
