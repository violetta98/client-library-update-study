package main

import (
	"context"
	"strings"

	"MODULE/client"
)

func call(url string, write bool) error {
	ctx := context.Background()
	docker, err := client.NewClientWithOpts(client.WithHost(strings.Replace(url, "http", "tcp", 1)))
	if err != nil {
		return err
	}
	if write {
		return docker.ImageTag(ctx, "a", "b:c")
	}
	_, err = docker.Info(ctx)
	return err
}
