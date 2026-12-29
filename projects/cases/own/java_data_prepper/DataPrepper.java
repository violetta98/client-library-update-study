/** opensearch-project/data-prepper: create one partition item with the DynamoDB store for source coordination. */
import org.opensearch.dataprepper.metrics.PluginMetrics;
import org.opensearch.dataprepper.model.source.coordinator.SourcePartitionStatus;
import org.opensearch.dataprepper.plugins.sourcecoordinator.dynamodb.*;

class DataPrepper {
    public static void main(String[] args) {
        DynamoStoreSettings settings = new DynamoStoreSettings("table", "us-east-1", null, null, true, null, null, null);
        DynamoDbSourceCoordinationStore store = new DynamoDbSourceCoordinationStore(settings, PluginMetrics.fromNames("a", "b"));
        store.initializeStore();
        store.tryCreatePartitionItem("source", "partition", SourcePartitionStatus.UNASSIGNED, 0L, null, false);
        System.exit(0);
    }
}
