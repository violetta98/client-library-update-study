package main

import (
	"errors"

	"MODULE"
)

func call(url string, write bool) error {
	request := req.C().R()
	var response *req.Response
	var err error
	if write {
		response, err = request.SetBodyJsonMarshal(map[string]int{"a": 1}).Post(url + "/item")
	} else {
		response, err = request.Get(url + "/item")
	}
	if err == nil && response.StatusCode >= 400 {
		return errors.New(response.Status)
	}
	return err
}
