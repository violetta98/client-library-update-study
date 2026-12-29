import com.openai.client.OpenAIClient;
import com.openai.client.okhttp.OpenAIOkHttpClient;
import com.openai.models.chat.completions.ChatCompletionCreateParams;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OpenAIClient client = OpenAIOkHttpClient.builder().baseUrl(url).apiKey("a").build();
        if (write) client.chat().completions().create(ChatCompletionCreateParams.builder().model("m").addUserMessage("a").build());
        else client.models().list();
    }
}
