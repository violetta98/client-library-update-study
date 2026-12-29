package main

import (
	"context"
	"time"

	tfe "MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	config := tfe.DefaultConfig()
	config.Address = url
	config.Token = "x"
	config.HTTPClient.Timeout = 5 * time.Second
	client, err := tfe.NewClient(config)
	if err != nil {
		return err
	}
	if write {
		_, err = client.Organizations.Create(ctx, tfe.OrganizationCreateOptions{Name: tfe.String("a"), Email: tfe.String("a@example.com")})
	} else {
		_, err = client.Organizations.Read(ctx, "a")
	}
	return err
}
