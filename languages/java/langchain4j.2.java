import dev.langchain4j.model.openai.OpenAiChatModel;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OpenAiChatModel.builder().baseUrl(url).apiKey("a").modelName("m").build().generate("a");
    }
}
