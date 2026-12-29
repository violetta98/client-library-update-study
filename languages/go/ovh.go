package main

import (
	"MODULE/ovh"
)

func call(url string, write bool) error {
	client, err := ovh.NewClient(url, "x", "y", "z")
	if err != nil {
		return err
	}
	var answer map[string]interface{}
	if write {
		return client.Post("/item", map[string]int{"a": 1}, &answer)
	}
	return client.Get("/item", &answer)
}
