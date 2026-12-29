import java.sql.*;
import java.util.Properties;

class Adapter {
    static void call(String url, boolean write) throws Exception {
        // The driver first logs in; that request is not measured.
        Properties settings = new Properties();
        settings.put("user", "a");
        settings.put("password", "b");
        settings.put("account", "c");
        settings.put("ssl", "off");
        settings.put("networkTimeout", 5000);
        Connection client = DriverManager.getConnection(url.replace("http", "jdbc:snowflake"), settings);
        if (write) client.createStatement().execute("INSERT INTO a VALUES (1)");
        else client.createStatement().executeQuery("SELECT 1");
    }
}
