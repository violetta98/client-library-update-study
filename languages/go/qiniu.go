package main

import (
	"strings"

	"MODULE/auth"
	"MODULE/storage"
)

func call(url string, write bool) error {
	host := strings.TrimPrefix(url, "http://")
	manager := storage.NewBucketManager(auth.New("x", "y"), &storage.Config{Zone: &storage.Zone{RsHost: host}})
	if write {
		return manager.Delete("b", "k")
	}
	_, err := manager.Stat("b", "k")
	return err
}
