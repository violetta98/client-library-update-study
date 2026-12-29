import com.cloudinary.Cloudinary;
import java.util.Map;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Cloudinary client = new Cloudinary(Map.of("cloud_name", "c", "api_key", "a", "api_secret", "b", "upload_prefix", url));
        if (write) client.uploader().upload("a".getBytes(), Map.of("resource_type", "raw"));
        else client.api().ping(Map.of());
    }
}
