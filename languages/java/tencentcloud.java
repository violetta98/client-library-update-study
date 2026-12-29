import com.tencentcloudapi.common.Credential;
import com.tencentcloudapi.common.profile.*;
import com.tencentcloudapi.cvm.v20170312.CvmClient;
import com.tencentcloudapi.cvm.v20170312.models.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        HttpProfile http = new HttpProfile();
        http.setProtocol("http://");
        http.setEndpoint(url.substring("http://".length()));
        ClientProfile profile = new ClientProfile();
        profile.setHttpProfile(http);
        CvmClient client = new CvmClient(new Credential("a", "b"), "ap-guangzhou", profile);
        if (write) client.RunInstances(new RunInstancesRequest());
        else client.DescribeZones(new DescribeZonesRequest());
    }
}
