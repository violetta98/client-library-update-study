package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := mailgun.NewMailgun("example.com", "x")
	client.SetAPIBase(url + "/v3")
	var err error
	if write {
		_, _, err = client.Send(ctx, mailgun.NewMessage("a@example.com", "a", "b", "b@example.com"))
	} else {
		_, err = client.GetDomain(ctx, "example.com", nil)
	}
	return err
}
