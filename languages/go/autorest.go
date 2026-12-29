package main

import (
	"net/http"

	"MODULE"
)

func call(url string, write bool) error {
	steps := []autorest.PrepareDecorator{autorest.WithBaseURL(url), autorest.WithPath("/item")}
	if write {
		steps = append(steps, autorest.AsPost(), autorest.WithJSON(map[string]int{"a": 1}))
	}
	request, err := autorest.Prepare(&http.Request{}, steps...)
	if err != nil {
		return err
	}
	client := autorest.NewClientWithUserAgent("study")
	response, err := client.Do(request)
	if err != nil {
		return err
	}
	return autorest.Respond(response, autorest.WithErrorUnlessStatusCode(200), autorest.ByClosing())
}
