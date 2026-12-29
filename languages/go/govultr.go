package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := govultr.NewClient(nil)
	if err := client.SetBaseURL(url); err != nil {
		return err
	}
	var err error
	if write {
		_, _, err = client.SSHKey.Create(ctx, &govultr.SSHKeyReq{Name: "a", SSHKey: "b"})
	} else {
		_, _, err = client.SSHKey.Get(ctx, "1")
	}
	return err
}
