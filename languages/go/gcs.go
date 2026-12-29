package main

import (
	"context"

	"MODULE"
	"google.golang.org/api/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := storage.NewClient(ctx, option.WithEndpoint(url+"/storage/v1/"), option.WithoutAuthentication())
	if err != nil {
		return err
	}
	bucket := client.Bucket("b")
	if write {
		return bucket.Create(ctx, "p", nil)
	}
	_, err = bucket.Attrs(ctx)
	return err
}
