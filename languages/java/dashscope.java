import com.alibaba.dashscope.aigc.generation.*;
import com.alibaba.dashscope.utils.Constants;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Constants.baseHttpApiUrl = url;
        new Generation().call(GenerationParam.builder().apiKey("a").model("m").prompt("a").build());
    }
}
