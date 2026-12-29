package main

import (
	"context"

	tfe "MODULE"
	"MODULE/api/models"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := tfe.NewClient(&tfe.Config{Address: url, Token: "x"})
	if err != nil {
		return err
	}
	if write {
		body := models.NewOrganizationsEnvelope()
		body.SetData(models.NewOrganizations())
		_, err = client.API.Organizations().Post(ctx, body, nil)
	} else {
		_, err = client.API.Organizations().ByOrganization_name("a").Get(ctx, nil)
	}
	return err
}
