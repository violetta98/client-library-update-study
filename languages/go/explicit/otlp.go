package main

import (
	"context"
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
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
	options := []otlptracehttp.Option{
		otlptracehttp.WithEndpoint(strings.TrimPrefix(url, "http://")), otlptracehttp.WithInsecure(),
		otlptracehttp.WithTimeout(5 * time.Second),
	}
	if retries() == 0 { // retries are limited by time only, there is no number
		options = append(options, otlptracehttp.WithRetry(otlptracehttp.RetryConfig{Enabled: false}))
	}
	exporter, err := otlptracehttp.New(ctx, options...)
	if err != nil {
		return err
	}
	return exporter.ExportSpans(ctx, tracetest.SpanStubs{{Name: "a"}}.Snapshots())
}
