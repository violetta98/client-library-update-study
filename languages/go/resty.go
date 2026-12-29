package main

import (
	"errors"

	resty "MODULE"
)

func call(url string, write bool) error {
	request := resty.New().R()
	var response *resty.Response
	var err error
	if write {
		response, err = request.SetBody(map[string]int{"a": 1}).Post(url + "/item")
	} else {
		response, err = request.Get(url + "/item")
	}
	if err == nil && response.IsError() {
		return errors.New(response.Status())
	}
	return err
}
