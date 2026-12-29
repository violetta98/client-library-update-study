package main

import (
	"context"
	"strings"

	"MODULE"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
)

func call(url string, write bool) error {
	ctx := context.Background()
	exporter, err := otlptracehttp.New(ctx, otlptracehttp.WithEndpoint(strings.TrimPrefix(url, "http://")), otlptracehttp.WithInsecure())
	if err != nil {
		return err
	}
	return exporter.ExportSpans(ctx, tracetest.SpanStubs{{Name: "a"}}.Snapshots())
}
