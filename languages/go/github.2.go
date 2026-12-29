package main

import (
	"context"
	"net/url"

	"MODULE/github"
)

func call(address string, write bool) error {
	ctx := context.Background()
	client := github.NewClient(nil)
	base, err := url.Parse(address + "/")
	if err != nil {
		return err
	}
	client.BaseURL = base
	if write {
		title := "a"
		_, _, err = client.Issues.Create(ctx, "a", "b", &github.IssueRequest{Title: &title})
	} else {
		_, _, err = client.Repositories.Get(ctx, "a", "b")
	}
	return err
}
