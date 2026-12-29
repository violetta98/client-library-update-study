package main

import (
	meilisearch "MODULE"
)

func call(url string, write bool) error {
	client := meilisearch.NewClient(meilisearch.ClientConfig{Host: url, APIKey: "x"})
	var err error
	if write {
		_, err = client.CreateIndex(&meilisearch.IndexConfig{Uid: "a"})
	} else {
		_, err = client.GetVersion()
	}
	return err
}
