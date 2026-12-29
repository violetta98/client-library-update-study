// strelov1/freehire: receive one batch of mail notices from the queue, as the mail-ingest service of the project does.
package main

import (
	"context"
	"os"

	"github.com/strelov1/freehire/internal/application/mailingest"
)

func main() {
	url := os.Getenv("SERVICE_URL")
	os.Setenv("AWS_ENDPOINT_URL_SQS", url)
	os.Setenv("AWS_ACCESS_KEY_ID", "x")
	os.Setenv("AWS_SECRET_ACCESS_KEY", "y")
	source, err := mailingest.NewSESSource(context.Background(), "us-east-1", url+"/1/q", "b")
	if err != nil {
		panic(err)
	}
	if _, err := source.Receive(context.Background()); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
