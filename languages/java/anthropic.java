import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.anthropic.models.messages.MessageCreateParams;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        AnthropicClient client = AnthropicOkHttpClient.builder().baseUrl(url).apiKey("a").build();
        if (write) client.messages().create(MessageCreateParams.builder().model("m").maxTokens(1L).addUserMessage("a").build());
        else client.models().list();
    }
}
