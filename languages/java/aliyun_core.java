import com.aliyuncs.*;
import com.aliyuncs.http.*;
import com.aliyuncs.profile.DefaultProfile;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        IAcsClient client = new DefaultAcsClient(DefaultProfile.getProfile("cn-hangzhou", "a", "b"));
        CommonRequest request = new CommonRequest();
        request.setSysProtocol(ProtocolType.HTTP);
        request.setSysMethod(write ? MethodType.POST : MethodType.GET);
        request.setSysDomain(url.substring("http://".length()));
        request.setSysVersion("2020-01-01");
        request.setSysAction(write ? "CreateItem" : "GetItem");
        CommonResponse response = client.getCommonResponse(request);
        if (response.getHttpStatus() >= 300) throw new Exception("HTTP " + response.getHttpStatus());
    }
}
