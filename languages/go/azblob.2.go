package main

import (
	"context"
	"strings"

	"MODULE"
	"github.com/Azure/azure-sdk-for-go/sdk/azcore/streaming"
)

func call(url string, write bool) error {
	ctx := context.Background()
	if write {
		client, err := azblob.NewBlockBlobClientWithNoCredential(url+"/account/c/b", nil)
		if err != nil {
			return err
		}
		_, err = client.Upload(ctx, streaming.NopCloser(strings.NewReader("a")), nil)
		return err
	}
	client, err := azblob.NewContainerClientWithNoCredential(url+"/account/c", nil)
	if err != nil {
		return err
	}
	_, err = client.GetProperties(ctx, nil)
	return err
}
