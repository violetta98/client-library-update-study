package main

import (
	"database/sql"
	"net/url"
	"os"
	"strconv"
	"time"

	gosnowflake "MODULE"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(address string, write bool) error {
	server, err := url.Parse(address)
	if err != nil {
		return err
	}
	port, err := strconv.Atoi(server.Port())
	if err != nil {
		return err
	}
	dsn, err := gosnowflake.DSN(&gosnowflake.Config{
		Account: "a", User: "u", Password: "p", Protocol: "http", Host: server.Hostname(), Port: port,
		ClientTimeout: 5 * time.Second, MaxRetryCount: retries(), // 0 means the default of 7; no way to turn retries off is documented
	})
	if err != nil {
		return err
	}
	db, err := sql.Open("snowflake", dsn)
	if err != nil {
		return err
	}
	if write {
		_, err = db.Exec("INSERT INTO a VALUES (1)")
		return err
	}
	var value string
	return db.QueryRow("SELECT 1").Scan(&value)
}
