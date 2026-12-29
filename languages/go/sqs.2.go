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
	client := sqs.NewFromConfig(settings, func(options *sqs.Options) {
		options.EndpointResolver = sqs.EndpointResolverFromURL(url)
	})
	var err error
	if write {
		_, err = client.SendMessage(ctx, &sqs.SendMessageInput{QueueUrl: aws.String(url + "/q"), MessageBody: aws.String("a")})
	} else {
		_, err = client.ListQueues(ctx, &sqs.ListQueuesInput{})
	}
	return err
}
