import java.net.URI;
import java.util.Map;
import software.amazon.awssdk.auth.credentials.*;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.dynamodb.DynamoDbClient;
import software.amazon.awssdk.services.dynamodb.model.AttributeValue;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        DynamoDbClient client = DynamoDbClient.builder().endpointOverride(URI.create(url)).region(Region.US_EAST_1)
            .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create("a", "b"))).build();
        Map<String, AttributeValue> item = Map.of("id", AttributeValue.builder().s("1").build());
        if (write) client.putItem(r -> r.tableName("a").item(item));
        else client.getItem(r -> r.tableName("a").key(item));
    }
}
