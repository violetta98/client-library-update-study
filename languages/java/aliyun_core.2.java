import com.aliyuncs.*;
import com.aliyuncs.http.*;
import com.aliyuncs.profile.DefaultProfile;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        IAcsClient client = new DefaultAcsClient(DefaultProfile.getProfile("cn-hangzhou", "a", "b"));
        CommonRequest request = new CommonRequest();
        request.setProtocol(ProtocolType.HTTP);
        request.setMethod(write ? MethodType.POST : MethodType.GET);
        request.setDomain(url.substring("http://".length()));
        request.setVersion("2020-01-01");
        request.setAction(write ? "CreateItem" : "GetItem");
        CommonResponse response = client.getCommonResponse(request);
        if (response.getHttpStatus() >= 300) throw new Exception("HTTP " + response.getHttpStatus());
    }
}
