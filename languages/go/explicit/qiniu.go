package main

import (
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE/auth"
	"MODULE/client"
	"MODULE/storage"
	"MODULE/storagev2/retrier"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	host := strings.TrimPrefix(url, "http://")
	limited := client.Client{Client: &http.Client{Transport: client.DefaultTransport, Timeout: 5 * time.Second}}
	options := storage.BucketManagerOptions{RetryMax: retries()}
	if retries() == 0 {
		options.Retrier = retrier.NewNeverRetrier() // since 7.22.0 RetryMax 0 means the default of 3
	}
	manager := storage.NewBucketManagerExWithOptions(auth.New("x", "y"), &storage.Config{Zone: &storage.Zone{RsHost: host}},
		&limited, options)
	if write {
		return manager.Delete("b", "k")
	}
	_, err := manager.Stat("b", "k")
	return err
}
