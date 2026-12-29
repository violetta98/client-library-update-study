import com.google.cloud.NoCredentials;
import com.google.cloud.bigquery.*;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        BigQuery client = BigQueryOptions.newBuilder().setHost(url).setProjectId("p")
            .setCredentials(NoCredentials.getInstance())
            .setTransportOptions(BigQueryOptions.getDefaultHttpTransportOptions().toBuilder().setReadTimeout(5000).build())
            // setMaxAttempts counts all attempts.
            .setRetrySettings(BigQueryOptions.getDefaultRetrySettings().toBuilder().setMaxAttempts(RETRIES + 1).build()).build().getService();
        if (write) client.create(DatasetInfo.of("d"));
        else client.listDatasets();
    }
}
