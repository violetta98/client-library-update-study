package main

import (
	"strings"

	"MODULE/aws"
	"MODULE/aws/credentials"
	"MODULE/aws/session"
	"MODULE/service/s3"
)

func call(url string, write bool) error {
	settings, err := session.NewSession(&aws.Config{
		Region:           aws.String("us-east-1"),
		Endpoint:         aws.String(url),
		Credentials:      credentials.NewStaticCredentials("x", "y", ""),
		S3ForcePathStyle: aws.Bool(true),
	})
	if err != nil {
		return err
	}
	client := s3.New(settings)
	if write {
		_, err = client.PutObject(&s3.PutObjectInput{Bucket: aws.String("b"), Key: aws.String("k"), Body: strings.NewReader("a")})
	} else {
		_, err = client.HeadObject(&s3.HeadObjectInput{Bucket: aws.String("b"), Key: aws.String("k")})
	}
	return err
}
