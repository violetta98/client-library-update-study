import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.core.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        DockerClientConfig config = DefaultDockerClientConfig.createDefaultConfigBuilder()
            .withDockerHost(url.replace("http", "tcp")).build();
        DockerClient client = DockerClientBuilder.getInstance(config).build();
        if (write) client.createVolumeCmd().withName("a").exec();
        else client.listVolumesCmd().exec();
    }
}
