package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := mailgun.NewMailgun("x")
	if err := client.SetAPIBase(url); err != nil {
		return err
	}
	var err error
	if write {
		_, err = client.Send(ctx, mailgun.NewMessage("example.com", "a@example.com", "a", "b", "b@example.com"))
	} else {
		_, err = client.GetDomain(ctx, "example.com", nil)
	}
	return err
}
