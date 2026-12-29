package main

import (
	"context"
	"net/http"
	"net/url"
	"os"
	"strconv"
	"time"

	svix "MODULE/go"
	"MODULE/go/models"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(address string, write bool) error {
	ctx := context.Background()
	server, err := url.Parse(address)
	if err != nil {
		return err
	}
	schedule := []time.Duration{50 * time.Microsecond, 100 * time.Microsecond}[:retries()] // the first two default waits
	client, err := svix.New("x", &svix.SvixOptions{
		ServerUrl:     server,
		HTTPClient:    &http.Client{Timeout: 5 * time.Second},
		RetrySchedule: &schedule,
	})
	if err != nil {
		return err
	}
	if write {
		_, err = client.Application.Create(ctx, models.ApplicationIn{Name: "a"}, nil)
	} else {
		_, err = client.Application.List(ctx, nil)
	}
	return err
}
