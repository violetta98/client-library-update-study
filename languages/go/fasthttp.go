package main

import (
	"fmt"

	"MODULE"
)

func call(url string, write bool) error {
	request := fasthttp.AcquireRequest()
	response := fasthttp.AcquireResponse()
	request.SetRequestURI(url + "/item")
	if write {
		request.Header.SetMethod("POST")
		request.Header.SetContentType("application/json")
		request.SetBodyString(`{"a":1}`)
	}
	err := fasthttp.Do(request, response)
	if err == nil && response.StatusCode() >= 400 {
		return fmt.Errorf("HTTP %d", response.StatusCode())
	}
	return err
}
