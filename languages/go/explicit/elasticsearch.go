package main

import (
	"errors"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	elasticsearch "MODULE"
	"MODULE/esapi"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.ResponseHeaderTimeout = 5 * time.Second
	client, err := elasticsearch.NewClient(elasticsearch.Config{
		Addresses: []string{url}, Transport: transport,
		MaxRetries: retries(), DisableRetry: retries() == 0, // MaxRetries 0 means the default of 3
	})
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
