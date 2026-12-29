package main

import (
	"context"
	"net/url"

	svix "MODULE/go"
	"MODULE/go/models"
)

func call(address string, write bool) error {
	ctx := context.Background()
	server, err := url.Parse(address)
	if err != nil {
		return err
	}
	client, err := svix.New("x", &svix.SvixOptions{ServerUrl: server})
	if err != nil {
		return err
	}
	if write {
		_, err = client.Application().Create(ctx, models.ApplicationIn{Name: "a"}, nil)
	} else {
		_, err = client.Application().List(ctx, nil)
	}
	return err
}
