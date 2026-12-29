package main

import (
	"context"
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE"
	"github.com/Azure/azure-sdk-for-go/sdk/azcore/policy"
	"github.com/Azure/azure-sdk-for-go/sdk/azcore/streaming"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	ctx := context.Background()
	options := &azblob.ClientOptions{Retry: policy.RetryOptions{MaxRetries: int32(retries()), TryTimeout: 5 * time.Second}}
	if retries() == 0 {
		options.Retry.MaxRetries = -1 // 0 means the default of 3
	}
	if write {
		client, err := azblob.NewBlockBlobClientWithNoCredential(url+"/account/c/b", options)
		if err != nil {
			return err
		}
		_, err = client.Upload(ctx, streaming.NopCloser(strings.NewReader("a")), nil)
		return err
	}
	client, err := azblob.NewContainerClientWithNoCredential(url+"/account/c", options)
	if err != nil {
		return err
	}
	_, err = client.GetProperties(ctx, nil)
	return err
}
