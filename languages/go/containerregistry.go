package main

import (
	"strings"

	"MODULE/pkg/name"
	"MODULE/pkg/v1/empty"
	"MODULE/pkg/v1/remote"
)

func call(url string, write bool) error {
	tag, err := name.NewTag(strings.TrimPrefix(url, "http://") + "/abc:latest")
	if err != nil {
		return err
	}
	if write {
		return remote.Tag(tag, empty.Image)
	}
	_, err = remote.Get(tag)
	return err
}
