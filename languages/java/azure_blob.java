import com.azure.storage.blob.*;
import java.io.ByteArrayInputStream;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        BlobContainerClient client = new BlobServiceClientBuilder()
            .connectionString("DefaultEndpointsProtocol=http;AccountName=a;AccountKey=YQ==;BlobEndpoint=" + url + "/a;")
            .buildClient().getBlobContainerClient("c");
        if (write) client.getBlobClient("b").getBlockBlobClient().upload(new ByteArrayInputStream("a".getBytes()), 1, true);
        else client.getProperties();
    }
}
