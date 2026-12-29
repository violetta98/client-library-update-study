import com.amazonaws.auth.*;
import com.amazonaws.client.builder.AwsClientBuilder.EndpointConfiguration;
import com.amazonaws.services.sqs.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        AmazonSQS client = AmazonSQSClientBuilder.standard()
            .withEndpointConfiguration(new EndpointConfiguration(url, "us-east-1"))
            .withCredentials(new AWSStaticCredentialsProvider(new BasicAWSCredentials("a", "b"))).build();
        if (write) client.createQueue("a");
        else client.listQueues();
    }
}
