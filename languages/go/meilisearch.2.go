package main

import (
	meilisearch "MODULE"
)

func call(url string, write bool) error {
	client := meilisearch.New(url, meilisearch.WithAPIKey("x"))
	var err error
	if write {
		_, err = client.CreateIndex(&meilisearch.IndexConfig{Uid: "a"})
	} else {
		_, err = client.Version()
	}
	return err
}
