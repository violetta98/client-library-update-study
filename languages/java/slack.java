import com.slack.api.*;
import com.slack.api.methods.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        SlackConfig config = new SlackConfig();
        config.setMethodsEndpointUrlPrefix(url + "/api/");
        MethodsClient client = Slack.getInstance(config).methods("xoxb-a");
        SlackApiTextResponse response = write
            ? client.chatPostMessage(r -> r.channel("C1").text("a"))
            : client.conversationsList(r -> r);
        if (!response.isOk()) throw new Exception(response.getError());
    }
}
