import com.pengrad.telegrambot.TelegramBot;
import com.pengrad.telegrambot.request.*;
import com.pengrad.telegrambot.response.BaseResponse;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        TelegramBot client = new TelegramBot.Builder("1:a").apiUrl(url + "/bot").build();
        BaseResponse response = write ? client.execute(new SendMessage(1L, "a")) : client.execute(new GetMe());
        if (!response.isOk()) throw new Exception(response.errorCode() + " " + response.description());
    }
}
