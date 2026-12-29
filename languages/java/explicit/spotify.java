import java.net.URI;
import se.michaelthelin.spotify.SpotifyApi;
import se.michaelthelin.spotify.SpotifyHttpManager;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        URI address = URI.create(url);
        SpotifyApi client = SpotifyApi.builder().setScheme("http").setHost(address.getHost()).setPort(address.getPort())
            .setAccessToken("a").setHttpManager(new SpotifyHttpManager.Builder().setSocketTimeout(5000).build()).build();
        if (write) client.saveAlbumsForCurrentUser("1").build().execute();
        else client.getTrack("1").build().execute();
    }
}
