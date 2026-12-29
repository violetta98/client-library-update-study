package main

import (
	"context"
	"os"
	"strconv"
	"time"

	"MODULE"
	"github.com/aws/aws-sdk-go-v2/aws"
	awshttp "github.com/aws/aws-sdk-go-v2/aws/transport/http"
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
	settings := aws.Config{
		Region: "us-east-1",
		Credentials: aws.CredentialsProviderFunc(func(context.Context) (aws.Credentials, error) {
			return aws.Credentials{AccessKeyID: "x", SecretAccessKey: "y"}, nil
		}),
	}
	client := sts.NewFromConfig(settings, func(options *sts.Options) {
		options.BaseEndpoint = aws.String(url)
		options.HTTPClient = awshttp.NewBuildableClient().WithTimeout(5 * time.Second)
		options.RetryMaxAttempts = retries() + 1 // counts the first attempt
	})
	var err error
	if write {
		_, err = client.AssumeRole(ctx, &sts.AssumeRoleInput{RoleArn: aws.String("arn:aws:iam::1:role/a"), RoleSessionName: aws.String("ab")})
	} else {
		_, err = client.GetCallerIdentity(ctx, &sts.GetCallerIdentityInput{})
	}
	return err
}
