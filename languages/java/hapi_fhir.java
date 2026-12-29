import ca.uhn.fhir.context.FhirContext;
import ca.uhn.fhir.rest.client.api.IGenericClient;
import org.hl7.fhir.r4.model.Patient;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        IGenericClient client = FhirContext.forR4().newRestfulGenericClient(url);
        if (write) client.create().resource(new Patient()).execute();
        else client.read().resource(Patient.class).withId("1").execute();
    }
}
