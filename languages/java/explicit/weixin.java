import me.chanjar.weixin.common.util.http.apache.DefaultApacheHttpClientBuilder;
import me.chanjar.weixin.mp.api.impl.WxMpServiceImpl;
import me.chanjar.weixin.mp.bean.tag.WxUserTag;
import me.chanjar.weixin.mp.bean.WxMpHostConfig;
import me.chanjar.weixin.mp.config.impl.WxMpDefaultConfigImpl;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // The client first asks for a token; that request is not measured.
        WxMpDefaultConfigImpl config = new WxMpDefaultConfigImpl();
        config.setAppId("a");
        config.setSecret("b");
        config.setHostConfig(WxMpHostConfig.builder().apiHost(url).openHost(url).mpHost(url).build());
        DefaultApacheHttpClientBuilder http = DefaultApacheHttpClientBuilder.get();
        http.setSoTimeout(5000);
        config.setApacheHttpClientBuilder(http);
        WxMpServiceImpl client = new WxMpServiceImpl();
        client.setWxMpConfigStorage(config);
        client.setMaxRetryTimes(RETRIES);
        if (write) client.getUserTagService().tagCreate("a");
        else client.getUserTagService().tagGet();
    }
}
