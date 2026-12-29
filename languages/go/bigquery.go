package main

import (
	"context"

	"MODULE"
	"google.golang.org/api/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := bigquery.NewClient(ctx, "p", option.WithEndpoint(url+"/"), option.WithoutAuthentication())
	if err != nil {
		return err
	}
	dataset := client.Dataset("d")
	if write {
		return dataset.Create(ctx, nil)
	}
	_, err = dataset.Metadata(ctx)
	return err
}
