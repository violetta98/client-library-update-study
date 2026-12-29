package main

import (
	"strings"

	minio "MODULE"
)

func call(url string, write bool) error {
	client, err := minio.New(strings.TrimPrefix(url, "http://"), "x", "y", false)
	if err != nil {
		return err
	}
	if write {
		_, err = client.PutObject("bucket", "k", strings.NewReader("a"), 1, minio.PutObjectOptions{})
	} else {
		_, err = client.StatObject("bucket", "k", minio.StatObjectOptions{})
	}
	return err
}
