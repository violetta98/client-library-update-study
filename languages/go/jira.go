package main

import (
	jira "MODULE"
)

func call(url string, write bool) error {
	client, err := jira.NewClient(nil, url)
	if err != nil {
		return err
	}
	if write {
		_, _, err = client.Issue.Create(&jira.Issue{Fields: &jira.IssueFields{Summary: "a"}})
	} else {
		_, _, err = client.Issue.Get("A-1", nil)
	}
	return err
}
