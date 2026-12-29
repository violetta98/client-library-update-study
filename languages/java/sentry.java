import io.sentry.Sentry;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        Sentry.init(options -> options.setDsn(url.replace("http://", "http://a@") + "/1"));
        Sentry.captureMessage("a");
        Sentry.close();
    }
}
