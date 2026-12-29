package main

import (
	"context"

	meilisearch "MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := meilisearch.New(url, meilisearch.WithAPIKey("x"))
	var err error
	if write {
		_, err = client.CreateIndex(ctx, &meilisearch.IndexConfig{Uid: "a"})
	} else {
		_, err = client.Version(ctx)
	}
	return err
}
