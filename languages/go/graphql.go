package main

import (
	"context"

	graphql "MODULE"
)

func call(url string, write bool) error {
	client := graphql.NewClient(url+"/graphql", nil)
	var answer struct{ A int }
	if write {
		return client.Mutate(context.Background(), &answer, nil)
	}
	return client.Query(context.Background(), &answer, nil)
}
