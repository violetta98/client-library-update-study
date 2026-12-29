package main

import (
	gitlab "MODULE"
)

func call(url string, write bool) error {
	client, err := gitlab.NewClient("x", gitlab.WithBaseURL(url))
	if err != nil {
		return err
	}
	if write {
		_, _, err = client.Projects.CreateProject(&gitlab.CreateProjectOptions{Name: gitlab.Ptr("a")})
	} else {
		_, _, err = client.Projects.GetProject(1, nil)
	}
	return err
}
