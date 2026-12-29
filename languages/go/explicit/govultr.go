package main

import (
	"context"
	"net/http"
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
	ctx := context.Background()
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.DisableKeepAlives = true // as in the default client
	client := govultr.NewClient(&http.Client{Transport: transport, Timeout: 5 * time.Second})
	client.SetRetryLimit(retries())
	if err := client.SetBaseURL(url); err != nil {
		return err
	}
	var err error
	if write {
		_, _, err = client.SSHKey.Create(ctx, &govultr.SSHKeyReq{Name: "a", SSHKey: "b"})
	} else {
		_, _, err = client.SSHKey.Get(ctx, "1")
	}
	return err
}
