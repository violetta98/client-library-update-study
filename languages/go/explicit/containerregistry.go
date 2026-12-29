package main

import (
	"net/http"
	"strings"
	"time"

	"MODULE/pkg/name"
	"MODULE/pkg/v1/empty"
	"MODULE/pkg/v1/remote"
)

func call(url string, write bool) error {
	tag, err := name.NewTag(strings.TrimPrefix(url, "http://") + "/abc:latest")
	if err != nil {
		return err
	}
	transport := http.DefaultTransport.(*http.Transport).Clone()
	transport.ResponseHeaderTimeout = 5 * time.Second
	if write {
		return remote.Tag(tag, empty.Image, remote.WithTransport(transport))
	}
	_, err = remote.Get(tag, remote.WithTransport(transport))
	return err
}
