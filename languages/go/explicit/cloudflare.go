package main

import (
	"context"
	"os"
	"strconv"
	"time"

	cloudflare "MODULE"
	"MODULE/option"
	"MODULE/zones"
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
	client := cloudflare.NewClient(option.WithAPIToken("x"), option.WithBaseURL(url+"/"),
		option.WithRequestTimeout(5*time.Second), option.WithMaxRetries(retries()))
	var err error
	if write {
		_, err = client.Zones.New(ctx, zones.ZoneNewParams{
			Account: cloudflare.F(zones.ZoneNewParamsAccount{ID: cloudflare.F("1")}),
			Name:    cloudflare.F("example.com"),
		})
	} else {
		_, err = client.Zones.List(ctx, zones.ZoneListParams{})
	}
	return err
}
