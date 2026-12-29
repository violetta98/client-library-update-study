package main

import (
	"context"
	"strings"

	minio "MODULE"
	"MODULE/pkg/credentials"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := minio.New(strings.TrimPrefix(url, "http://"), &minio.Options{Creds: credentials.NewStaticV4("x", "y", "")})
	if err != nil {
		return err
	}
	if write {
		_, err = client.PutObject(ctx, "bucket", "k", strings.NewReader("a"), 1, minio.PutObjectOptions{})
	} else {
		_, err = client.StatObject(ctx, "bucket", "k", minio.StatObjectOptions{})
	}
	return err
}
