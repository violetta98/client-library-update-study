import java.util.concurrent.TimeUnit;
import org.apache.solr.client.solrj.SolrClient;
import org.apache.solr.client.solrj.impl.HttpJdkSolrClient;
import org.apache.solr.client.solrj.request.SolrQuery;
import org.apache.solr.client.solrj.response.XMLResponseParser;
import org.apache.solr.common.SolrInputDocument;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        // XML instead of the binary format, because the server answers with text.
        SolrClient client = new HttpJdkSolrClient.Builder(url + "/solr").withResponseParser(new XMLResponseParser())
            .withRequestTimeout(5, TimeUnit.SECONDS).build();
        if (write) {
            SolrInputDocument document = new SolrInputDocument();
            document.addField("id", "1");
            client.add("a", document);
        } else {
            client.query("a", new SolrQuery("*:*"));
        }
    }
}
