import dev.langchain4j.model.ollama.OllamaChatModel;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        OllamaChatModel.builder().baseUrl(url).modelName("m").build().generate("a");
    }
}
