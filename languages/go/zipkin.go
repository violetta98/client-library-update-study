package main

import (
	"context"

	"MODULE"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
)

func call(url string, write bool) error {
	exporter, err := zipkin.New(url + "/api/v2/spans")
	if err != nil {
		return err
	}
	return exporter.ExportSpans(context.Background(), tracetest.SpanStubs{{Name: "a"}}.Snapshots())
}
