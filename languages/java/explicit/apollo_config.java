import com.ctrip.framework.apollo.*;
import com.ctrip.framework.apollo.enums.ConfigSourceType;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        System.setProperty("app.id", "a");
        System.setProperty("apollo.configService", url);
        System.setProperty("apollo.readTimeout", "5000");  // there is no option for retries
        System.setProperty("apollo.cacheDir", "/tmp/apollo-" + ProcessHandle.current().pid());
        Config config = ConfigService.getAppConfig();
        if (config.getSourceType() != ConfigSourceType.REMOTE) throw new Exception("no remote configuration");
    }
}
