import java.net.URI;
import java.util.List;
import se.michaelthelin.spotify.SpotifyApi;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        SpotifyApi client = SpotifyApi.builder().setScheme("http").setHost(address.getHost()).setPort(address.getPort())
            .setAccessToken("a").build();
        if (write) client.saveAlbumsForCurrentUser(List.of("1")).build().execute();
        else client.getTrack("1").build().execute();
    }
}
