import dev.langchain4j.model.openai.OpenAiChatModel;
import java.time.Duration;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // maxRetries counts all attempts.
        OpenAiChatModel.builder().baseUrl(url).apiKey("a").modelName("m")
            .timeout(Duration.ofSeconds(5)).maxRetries(RETRIES + 1).build().generate("a");
    }
}
