package main

import (
	vault "MODULE"
)

func call(url string, write bool) error {
	config := vault.DefaultConfig()
	config.Address = url
	client, err := vault.NewClient(config)
	if err != nil {
		return err
	}
	client.SetToken("x")
	if write {
		_, err = client.Logical().Write("secret/a", map[string]interface{}{"a": "b"})
	} else {
		_, err = client.Logical().Read("secret/a")
	}
	return err
}
