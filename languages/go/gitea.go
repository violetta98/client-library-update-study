package main

import (
	"MODULE"
)

func call(url string, write bool) error {
	client, err := gitea.NewClient(url, gitea.SetToken("x"))
	if err != nil {
		return err
	}
	if write {
		_, _, err = client.CreateRepo(gitea.CreateRepoOption{Name: "a"})
	} else {
		_, _, err = client.GetMyUserInfo()
	}
	return err
}
