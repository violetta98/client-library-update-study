package main

import (
	"context"

	gophercloud "MODULE"
	"MODULE/openstack"
	"MODULE/openstack/networking/v2/networks"
)

func call(url string, write bool) error {
	ctx := context.Background()
	provider, err := openstack.NewClient(url)
	if err != nil {
		return err
	}
	provider.TokenID = "x"
	client := &gophercloud.ServiceClient{ProviderClient: provider, Endpoint: url + "/"}
	if write {
		_, err = networks.Create(ctx, client, networks.CreateOpts{Name: "a"}).Extract()
	} else {
		_, err = networks.Get(ctx, client, "1").Extract()
	}
	return err
}
