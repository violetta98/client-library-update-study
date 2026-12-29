package main

import (
	docker "MODULE"
)

func call(url string, write bool) error {
	client, err := docker.NewClient(url)
	if err != nil {
		return err
	}
	if write {
		return client.TagImage("a", docker.TagImageOptions{Repo: "b", Tag: "c"})
	}
	_, err = client.Info()
	return err
}
