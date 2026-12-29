package main

import (
	"context"
	"strings"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := redis.NewClient(&redis.Options{Addr: strings.TrimPrefix(url, "http://")})
	if write {
		return client.Incr(ctx, "a").Err()
	}
	return client.Get(ctx, "a").Err()
}
