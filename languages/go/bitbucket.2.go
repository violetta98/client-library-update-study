package main

import (
	bitbucket "MODULE"
)

func call(url string, write bool) error {
	client := bitbucket.NewBasicAuth("u", "p")
	client.SetApiBaseURL(url)
	var err error
	options := &bitbucket.RepositoryOptions{Owner: "a", RepoSlug: "b"}
	if write {
		_, err = client.Repositories.Repository.Create(options)
	} else {
		_, err = client.Repositories.Repository.Get(options)
	}
	return err
}
