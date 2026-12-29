package main

import (
	"context"

	"MODULE/github"
)

func call(url string, write bool) error {
	ctx := context.Background()
	base := url + "/"
	client, err := github.NewClient(github.WithURLs(&base, &base))
	if err != nil {
		return err
	}
	if write {
		title := "a"
		_, _, err = client.Issues.Create(ctx, "a", "b", &github.IssueRequest{Title: &title})
	} else {
		_, _, err = client.Repositories.Get(ctx, "a", "b")
	}
	return err
}
