package main

import (
	"MODULE"
)

// The library sends in the background and does not report a failed delivery.
func call(url string, write bool) error {
	client := rollbar.New("x", "test", "1", "host", "/")
	client.SetEndpoint(url + "/api/1/item/")
	client.Message("error", "a")
	return client.Close()
}
