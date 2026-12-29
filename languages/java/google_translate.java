import com.google.cloud.NoCredentials;
import com.google.cloud.translate.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Translate client = TranslateOptions.newBuilder().setHost(url).setProjectId("p")
            .setCredentials(NoCredentials.getInstance()).build().getService();
        if (write) client.translate("a", Translate.TranslateOption.targetLanguage("de"));
        else client.listSupportedLanguages();
    }
}
