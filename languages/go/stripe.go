package main

import (
	stripe "MODULE"
	"MODULE/customer"
)

func call(url string, write bool) error {
	stripe.Key = "x"
	stripe.SetBackend(stripe.APIBackend, stripe.GetBackendWithConfig(stripe.APIBackend, &stripe.BackendConfig{URL: &url}))
	var err error
	if write {
		_, err = customer.New(&stripe.CustomerParams{Name: stripe.String("a")})
	} else {
		_, err = customer.Get("1", nil)
	}
	return err
}
