package main

import (
	consul "MODULE"
)

func call(url string, write bool) error {
	client, err := consul.NewClient(&consul.Config{Address: url})
	if err != nil {
		return err
	}
	if write {
		_, err = client.KV().Put(&consul.KVPair{Key: "a", Value: []byte("b")}, nil)
	} else {
		_, _, err = client.KV().Get("a", nil)
	}
	return err
}
