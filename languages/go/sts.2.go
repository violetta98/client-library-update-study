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
	client := sts.NewFromConfig(settings, func(options *sts.Options) {
		options.EndpointResolver = sts.EndpointResolverFromURL(url)
	})
	var err error
	if write {
		_, err = client.AssumeRole(ctx, &sts.AssumeRoleInput{RoleArn: aws.String("arn:aws:iam::1:role/a"), RoleSessionName: aws.String("ab")})
	} else {
		_, err = client.GetCallerIdentity(ctx, &sts.GetCallerIdentityInput{})
	}
	return err
}
