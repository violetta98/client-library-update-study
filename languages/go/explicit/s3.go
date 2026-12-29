package main

import (
	"context"
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE"
	"github.com/aws/aws-sdk-go-v2/aws"
	awshttp "github.com/aws/aws-sdk-go-v2/aws/transport/http"
	"github.com/aws/aws-sdk-go-v2/config"
	"github.com/aws/aws-sdk-go-v2/credentials"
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
	settings, err := config.LoadDefaultConfig(ctx, config.WithRegion("us-east-1"),
		config.WithCredentialsProvider(credentials.NewStaticCredentialsProvider("x", "y", "")))
	if err != nil {
		return err
	}
	client := s3.NewFromConfig(settings, func(options *s3.Options) {
		options.BaseEndpoint = aws.String(url)
		options.HTTPClient = awshttp.NewBuildableClient().WithTimeout(5 * time.Second)
		options.RetryMaxAttempts = retries() + 1 // counts the first attempt
		options.UsePathStyle = true
	})
	if write {
		_, err = client.PutObject(ctx, &s3.PutObjectInput{Bucket: aws.String("b"), Key: aws.String("k"), Body: strings.NewReader("a")})
	} else {
		_, err = client.HeadObject(ctx, &s3.HeadObjectInput{Bucket: aws.String("b"), Key: aws.String("k")})
	}
	return err
}
