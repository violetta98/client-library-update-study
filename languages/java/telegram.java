import java.net.URI;
import org.telegram.telegrambots.client.okhttp.OkHttpTelegramClient;
import org.telegram.telegrambots.meta.TelegramUrl;
import org.telegram.telegrambots.meta.api.methods.GetMe;
import org.telegram.telegrambots.meta.api.methods.send.SendMessage;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        TelegramUrl server = TelegramUrl.builder().schema("http").host(address.getHost()).port(address.getPort()).build();
        OkHttpTelegramClient client = new OkHttpTelegramClient("1:a", server);
        if (write) client.execute(SendMessage.builder().chatId("1").text("a").build());
        else client.execute(new GetMe());
    }
}
