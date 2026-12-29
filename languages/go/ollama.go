package main

import (
	"context"
	"net/http"
	"net/url"

	"MODULE/api"
)

func call(address string, write bool) error {
	ctx := context.Background()
	base, err := url.Parse(address)
	if err != nil {
		return err
	}
	client := api.NewClient(base, http.DefaultClient)
	if write {
		request := &api.ChatRequest{Model: "m", Messages: []api.Message{{Role: "user", Content: "a"}}}
		return client.Chat(ctx, request, func(api.ChatResponse) error { return nil })
	}
	_, err = client.List(ctx)
	return err
}
