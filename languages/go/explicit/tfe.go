package main

import (
	"context"
	"os"
	"strconv"

	tfe "MODULE"
	"MODULE/api/models"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := tfe.NewClient(&tfe.Config{
		Address: url, Token: "x", RetryRateLimited: retries() > 0, RetryServerErrors: retries() > 0, RetryMaxRetries: retries(), // 0 means the default of 5
	})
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
