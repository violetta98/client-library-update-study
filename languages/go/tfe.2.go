package main

import (
	"context"

	tfe "MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := tfe.NewClient(&tfe.Config{Address: url, Token: "x"})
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
