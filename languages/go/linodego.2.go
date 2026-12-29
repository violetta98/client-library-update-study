package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := linodego.NewClient(nil)
	client.SetBaseURL(url)
	client.SetToken("x")
	var err error
	if write {
		_, err = client.CreateSSHKey(ctx, linodego.SSHKeyCreateOptions{Label: "a", SSHKey: "b"})
	} else {
		_, err = client.GetSSHKey(ctx, 1)
	}
	return err
}
