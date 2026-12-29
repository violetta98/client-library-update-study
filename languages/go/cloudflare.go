package main

import (
	"context"

	cloudflare "MODULE"
	"MODULE/option"
	"MODULE/zones"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := cloudflare.NewClient(option.WithAPIToken("x"), option.WithBaseURL(url+"/"))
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
