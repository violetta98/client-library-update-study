package main

import (
	"errors"

	bugsnag "MODULE"
)

func call(url string, write bool) error {
	notifier := bugsnag.New(bugsnag.Configuration{
		APIKey:       "00000000000000000000000000000000",
		Endpoints:    bugsnag.Endpoints{Notify: url + "/notify", Sessions: url + "/sessions"},
		Synchronous:  true, // otherwise the program ends before the request
		PanicHandler: func() {},
	})
	return notifier.Notify(errors.New("a"))
}
