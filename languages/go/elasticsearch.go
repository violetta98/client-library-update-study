package main

import (
	"errors"
	"strings"

	elasticsearch "MODULE"
	"MODULE/esapi"
)

func call(url string, write bool) error {
	client, err := elasticsearch.NewClient(elasticsearch.Config{Addresses: []string{url}})
	if err != nil {
		return err
	}
	var response *esapi.Response
	if write {
		response, err = client.Index("a", strings.NewReader(`{"a":1}`))
	} else {
		response, err = client.Get("a", "1")
	}
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if response.IsError() {
		return errors.New(response.Status())
	}
	return nil
}
