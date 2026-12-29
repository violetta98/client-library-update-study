package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := azblob.NewClientWithNoCredential(url+"/account", nil)
	if err != nil {
		return err
	}
	if write {
		_, err = client.UploadBuffer(ctx, "c", "b", []byte("a"), nil)
	} else {
		_, err = client.ServiceClient().NewContainerClient("c").GetProperties(ctx, nil)
	}
	return err
}
