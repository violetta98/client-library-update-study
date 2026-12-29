import com.alibaba.dashscope.aigc.generation.*;
import com.alibaba.dashscope.api.SynchronizeHalfDuplexApi;
import com.alibaba.dashscope.common.*;
import com.alibaba.dashscope.protocol.*;
import com.alibaba.dashscope.utils.Constants;
import java.time.Duration;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Constants.baseHttpApiUrl = url;
        // Generation takes no client options, only the variable DASHSCOPE_READ_TIMEOUT; the public class below it does.
        ApiServiceOption service = ApiServiceOption.builder().protocol(Protocol.HTTP).httpMethod(HttpMethod.POST)
            .streamingMode(StreamingMode.NONE).outputMode(OutputMode.ACCUMULATE).isSSE(false).taskGroup(TaskGroup.AIGC.getValue())
            .task(Task.TEXT_GENERATION.getValue()).function(Function.GENERATION.getValue()).build();
        ClientOptions options = ClientOptions.builder().protocol("http").readTimeout(Duration.ofSeconds(5)).build();
        GenerationResult.fromDashScopeResult(new SynchronizeHalfDuplexApi<GenerationParam>(options, service)
            .call(GenerationParam.builder().apiKey("a").model("m").prompt("a").build()));
    }
}
