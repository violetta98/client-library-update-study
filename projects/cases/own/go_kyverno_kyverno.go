// kyverno/kyverno: fetch the description of one image with the registry client of the project, set up as in cmd/kyverno/main.go.
package main

import (
	"context"
	"os"
	"strings"

	"github.com/kyverno/kyverno/pkg/registryclient"
)

func main() {
	client, err := registryclient.New(registryclient.WithTracing())
	if err != nil {
		panic(err)
	}
	if _, err := client.FetchImageDescriptor(context.Background(), strings.TrimPrefix(os.Getenv("SERVICE_URL"), "http://")+"/abc:latest"); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
