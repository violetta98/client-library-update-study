import com.aliyun.dysmsapi20170525.Client;
import com.aliyun.dysmsapi20170525.models.*;
import com.aliyun.teaopenapi.models.Config;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Config config = new Config().setAccessKeyId("a").setAccessKeySecret("b").setProtocol("HTTP")
            .setEndpoint(url.substring("http://".length()));
        Client client = new Client(config);
        if (write) client.sendSms(new SendSmsRequest().setPhoneNumbers("1").setSignName("a").setTemplateCode("b"));
        else client.querySendDetails(new QuerySendDetailsRequest().setPhoneNumber("1").setSendDate("20260101").setPageSize(1L).setCurrentPage(1L));
    }
}
