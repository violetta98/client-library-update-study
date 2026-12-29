import java.sql.*;
import java.util.Properties;

class Adapter {
    static final int RETRIES = Integer.parseInt(System.getenv().getOrDefault("RETRIES", "2"));

    static void call(String url, boolean write) throws Exception {
        Properties settings = new Properties();
        settings.put("user", "default");
        settings.put("password", "a");
        // Without these two values the driver first asks the server for them.
        settings.put("server_version", "24.3");
        settings.put("server_time_zone", "UTC");
        settings.put("compress", "false");  // the server answers with plain text
        settings.put("socket_timeout", "5000");
        settings.put("retry", String.valueOf(RETRIES));
        Connection client = DriverManager.getConnection(url.replace("http", "jdbc:clickhouse"), settings);
        if (write) client.createStatement().executeUpdate("INSERT INTO a VALUES (1)");
        else client.createStatement().executeQuery("SELECT 1");
    }
}
