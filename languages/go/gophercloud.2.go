package main

import (
	gophercloud "MODULE"
	"MODULE/openstack"
	"MODULE/openstack/networking/v2/networks"
)

func call(url string, write bool) error {
	provider, err := openstack.NewClient(url)
	if err != nil {
		return err
	}
	provider.TokenID = "x"
	client := &gophercloud.ServiceClient{ProviderClient: provider, Endpoint: url + "/"}
	if write {
		_, err = networks.Create(client, networks.CreateOpts{Name: "a"}).Extract()
	} else {
		_, err = networks.Get(client, "1").Extract()
	}
	return err
}
