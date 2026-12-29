package main

import (
	"context"
	"net/url"

	"MODULE"
)

func call(address string, write bool) error {
	ctx := context.Background()
	client := godo.NewFromToken("x")
	base, err := url.Parse(address + "/")
	if err != nil {
		return err
	}
	client.BaseURL = base
	if write {
		_, _, err = client.Tags.Create(ctx, &godo.TagCreateRequest{Name: "a"})
	} else {
		_, _, err = client.Account.Get(ctx)
	}
	return err
}
