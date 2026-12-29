package main

import (
	"net/url"

	bitbucket "MODULE"
)

func call(address string, write bool) error {
	client, err := bitbucket.NewBasicAuth("u", "p")
	if err != nil {
		return err
	}
	base, err := url.Parse(address)
	if err != nil {
		return err
	}
	client.SetApiBaseURL(*base)
	options := &bitbucket.RepositoryOptions{Owner: "a", RepoSlug: "b"}
	if write {
		_, err = client.Repositories.Repository.Create(options)
	} else {
		_, err = client.Repositories.Repository.Get(options)
	}
	return err
}
