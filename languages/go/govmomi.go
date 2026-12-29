package main

import (
	"context"
	"net/url"

	"MODULE/vim25/methods"
	"MODULE/vim25/soap"
	"MODULE/vim25/types"
)

func call(address string, write bool) error {
	ctx := context.Background()
	target, err := url.Parse(address + "/sdk")
	if err != nil {
		return err
	}
	client := soap.NewClient(target, true)
	if write {
		folder := types.ManagedObjectReference{Type: "Folder", Value: "f"}
		_, err = methods.CreateFolder(ctx, client, &types.CreateFolder{This: folder, Name: "a"})
	} else {
		_, err = methods.GetServiceContent(ctx, client)
	}
	return err
}
