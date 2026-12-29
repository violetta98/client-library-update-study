package main

import (
	"database/sql"
	"net/url"
	"strconv"

	gosnowflake "MODULE"
)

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
