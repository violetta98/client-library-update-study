import com.google.cloud.NoCredentials;
import com.google.cloud.bigquery.*;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        BigQuery client = BigQueryOptions.newBuilder().setHost(url).setProjectId("p")
            .setCredentials(NoCredentials.getInstance()).build().getService();
        if (write) client.create(DatasetInfo.of("d"));
        else client.listDatasets();
    }
}
