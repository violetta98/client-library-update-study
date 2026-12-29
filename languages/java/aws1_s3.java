import com.amazonaws.auth.*;
import com.amazonaws.client.builder.AwsClientBuilder.EndpointConfiguration;
import com.amazonaws.services.s3.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        AmazonS3 client = AmazonS3ClientBuilder.standard()
            .withEndpointConfiguration(new EndpointConfiguration(url, "us-east-1")).withPathStyleAccessEnabled(true)
            .withCredentials(new AWSStaticCredentialsProvider(new BasicAWSCredentials("a", "b"))).build();
        if (write) client.putObject("b", "k", "a");
        else client.getObjectAsString("b", "k");
    }
}
