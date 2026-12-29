import org.springframework.http.*;
import org.springframework.web.client.RestTemplate;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        RestTemplate client = new RestTemplate();
        if (write) {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            client.postForObject(url + "/item", new HttpEntity<>("{\"a\":1}", headers), String.class);
        } else {
            client.getForObject(url + "/item", String.class);
        }
    }
}
