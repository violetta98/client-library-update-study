package main

import (
	"strings"

	"MODULE/redis"
)

func call(url string, write bool) error {
	connection, err := redis.Dial("tcp", strings.TrimPrefix(url, "http://"))
	if err != nil {
		return err
	}
	if write {
		_, err = connection.Do("INCR", "a")
	} else {
		_, err = connection.Do("GET", "a")
	}
	return err
}
