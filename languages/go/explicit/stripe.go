package main

import (
	"net/http"
	"os"
	"strconv"
	"time"

	stripe "MODULE"
	"MODULE/customer"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	stripe.Key = "x"
	stripe.SetBackend(stripe.APIBackend, stripe.GetBackendWithConfig(stripe.APIBackend, &stripe.BackendConfig{
		URL:               &url,
		HTTPClient:        &http.Client{Timeout: 5 * time.Second},
		MaxNetworkRetries: stripe.Int64(int64(retries())),
	}))
	var err error
	if write {
		_, err = customer.New(&stripe.CustomerParams{Name: stripe.String("a")})
	} else {
		_, err = customer.Get("1", nil)
	}
	return err
}
