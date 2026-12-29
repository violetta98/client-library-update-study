import me.chanjar.weixin.mp.api.impl.WxMpServiceImpl;
import me.chanjar.weixin.mp.bean.tag.WxUserTag;
import me.chanjar.weixin.mp.bean.WxMpHostConfig;
import me.chanjar.weixin.mp.config.impl.WxMpDefaultConfigImpl;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        // The client first asks for a token; that request is not measured.
        WxMpDefaultConfigImpl config = new WxMpDefaultConfigImpl();
        config.setAppId("a");
        config.setSecret("b");
        config.setHostConfig(WxMpHostConfig.builder().apiHost(url).openHost(url).mpHost(url).build());
        WxMpServiceImpl client = new WxMpServiceImpl();
        client.setWxMpConfigStorage(config);
        if (write) client.getUserTagService().tagCreate("a");
        else client.getUserTagService().tagGet();
    }
}
