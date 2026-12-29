import com.influxdb.client.*;
import com.influxdb.client.domain.WritePrecision;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        InfluxDBClient client = InfluxDBClientFactory.create(url, "a".toCharArray(), "o", "b");
        if (write) client.getWriteApiBlocking().writeRecord(WritePrecision.NS, "a b=1");
        else client.getBucketsApi().findBuckets();
    }
}
