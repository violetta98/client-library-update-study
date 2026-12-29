package main

import (
	"context"

	"MODULE"
	"github.com/aws/aws-sdk-go-v2/aws"
)

func call(url string, write bool) error {
	ctx := context.Background()
	settings := aws.Config{
		Region: "us-east-1",
		Credentials: aws.CredentialsProviderFunc(func(context.Context) (aws.Credentials, error) {
			return aws.Credentials{AccessKeyID: "x", SecretAccessKey: "y"}, nil
		}),
	}
	client := sso.NewFromConfig(settings, func(options *sso.Options) {
		options.EndpointResolver = sso.EndpointResolverFromURL(url)
	})
	var err error
	if write {
		_, err = client.Logout(ctx, &sso.LogoutInput{AccessToken: aws.String("a")})
	} else {
		_, err = client.ListAccounts(ctx, &sso.ListAccountsInput{AccessToken: aws.String("a")})
	}
	return err
}
