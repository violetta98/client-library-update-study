// thomaspoignant/go-feature-flag: export one event to a queue with the SQS exporter of the project.
package main

import (
	"context"
	"os"

	"github.com/thomaspoignant/go-feature-flag/exporter"
	"github.com/thomaspoignant/go-feature-flag/exporter/sqsexporter"
)

func main() {
	url := os.Getenv("SERVICE_URL")
	os.Setenv("AWS_ENDPOINT_URL", url)
	os.Setenv("AWS_REGION", "us-east-1")
	os.Setenv("AWS_ACCESS_KEY_ID", "x")
	os.Setenv("AWS_SECRET_ACCESS_KEY", "y")
	export := sqsexporter.Exporter{QueueURL: url + "/1/q"}
	event := exporter.FeatureEvent{Kind: "feature", ContextKind: "user", UserKey: "u", CreationDate: 1700000000, Key: "flag", Variation: "a", Value: true}
	if err := export.Export(context.Background(), nil, []exporter.FeatureEvent{event}); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
