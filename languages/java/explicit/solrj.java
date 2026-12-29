import java.util.concurrent.TimeUnit;
import org.apache.solr.client.solrj.*;
import org.apache.solr.client.solrj.impl.*;
import org.apache.solr.common.SolrInputDocument;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        // XML instead of the binary format, because the server answers with text.
        System.setProperty("solr.httpclient.retries", String.valueOf(RETRIES));
        SolrClient client = new HttpSolrClient.Builder(url + "/solr").withResponseParser(new XMLResponseParser())
            .withSocketTimeout(5, TimeUnit.SECONDS).build();
        if (write) {
            SolrInputDocument document = new SolrInputDocument();
            document.addField("id", "1");
            client.add("a", document);
        } else {
            client.query("a", new SolrQuery("*:*"));
        }
    }
}
