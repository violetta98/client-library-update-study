package main

import (
	"errors"
	"net/http"

	retryablehttp "MODULE"
)

func call(url string, write bool) error {
	var response *http.Response
	var err error
	if write {
		response, err = retryablehttp.Post(url+"/item", "application/json", []byte(`{"a":1}`))
	} else {
		response, err = retryablehttp.Get(url + "/item")
	}
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if response.StatusCode >= 400 {
		return errors.New(response.Status)
	}
	return nil
}
