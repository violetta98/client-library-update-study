package main

import (
	"fmt"
	"os"
	"strconv"
	"time"

	"MODULE"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	request := fasthttp.AcquireRequest()
	response := fasthttp.AcquireResponse()
	request.SetRequestURI(url + "/item")
	if write {
		request.Header.SetMethod("POST")
		request.Header.SetContentType("application/json")
		request.SetBodyString(`{"a":1}`)
	}
	client := fasthttp.Client{ReadTimeout: 5 * time.Second, MaxIdemponentCallAttempts: retries() + 1} // counts the first attempt
	err := client.Do(request, response)
	if err == nil && response.StatusCode() >= 400 {
		return fmt.Errorf("HTTP %d", response.StatusCode())
	}
	return err
}
