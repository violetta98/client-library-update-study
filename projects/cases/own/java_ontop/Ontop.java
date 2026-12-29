/** ontop/ontop: answer one SPARQL query over a table in Snowflake, as the command "ontop query" does. */
import it.unibz.inf.ontop.injection.OntopSQLOWLAPIConfiguration;
import it.unibz.inf.ontop.rdf4j.repository.OntopRepository;
import org.eclipse.rdf4j.query.QueryLanguage;
import org.eclipse.rdf4j.query.TupleQueryResult;

class Ontop {
    public static void main(String[] args) {
        String url = System.getenv("SERVICE_URL").replace("http", "jdbc:snowflake") + "/?account=c&ssl=off&warehouse=w&db=d&schema=s";
        OntopSQLOWLAPIConfiguration configuration = OntopSQLOWLAPIConfiguration.defaultBuilder()
            .nativeOntopMappingFile(args[0] + "/mapping.obda").dbMetadataFile(args[0] + "/metadata.json")
            .jdbcUrl(url).jdbcUser("a").jdbcPassword("b").jdbcDriver("net.snowflake.client.jdbc.SnowflakeDriver").build();
        int code = 1;
        try (OntopRepository repository = OntopRepository.defaultRepository(configuration)) {
            repository.init();
            try (TupleQueryResult result = repository.getConnection()
                    .prepareTupleQuery(QueryLanguage.SPARQL, "SELECT ?b WHERE { ?b a <http://example.org/Book> }").evaluate()) {
                while (result.hasNext()) System.err.println(result.next());
            }
            code = 0;
        } catch (Exception error) {
            error.printStackTrace();
        }
        System.exit(code);
    }
}
