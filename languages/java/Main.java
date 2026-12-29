import java.util.Locale;

/** Runs one read or one write and prints the outcome: java Main URL read|write. */
public class Main {
    public static void main(String[] args) {
        boolean write = args[1].equals("write");
        long start = System.currentTimeMillis();
        long begin = System.nanoTime();
        String error = "";
        try {
            Adapter.call(args[0], write);
        } catch (Throwable e) {
            error = e.getClass().getSimpleName() + ": " + e.getMessage();
            if (e.getCause() != null) error += " / " + e.getCause();
        }
        double seconds = (System.nanoTime() - begin) / 1e9;
        error = error.substring(0, Math.min(300, error.length())).replaceAll("[^ -~]", " ").replace("\\", "/").replace("\"", "'");
        System.out.println(String.format(Locale.ROOT, "%n@@{\"start\": %.3f, \"seconds\": %.3f, \"error\": \"%s\"}", start / 1000.0, seconds, error));
        System.out.flush();
        Runtime.getRuntime().halt(0);
    }
}
