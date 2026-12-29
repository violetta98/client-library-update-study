package main

import (
	"context"

	"MODULE/hcloud"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := hcloud.NewClient(hcloud.WithEndpoint(url), hcloud.WithToken("x"))
	var err error
	if write {
		_, _, err = client.SSHKey.Create(ctx, hcloud.SSHKeyCreateOpts{Name: "a", PublicKey: "b"})
	} else {
		_, _, err = client.SSHKey.GetByID(ctx, 1)
	}
	return err
}
