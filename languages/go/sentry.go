package main

import (
	"errors"
	"strings"
	"time"

	sentry "MODULE"
)

// The library sends in the background and does not report a failed delivery.
func call(url string, write bool) error {
	err := sentry.Init(sentry.ClientOptions{Dsn: strings.Replace(url, "http://", "http://key@", 1) + "/1"})
	if err != nil {
		return err
	}
	sentry.CaptureMessage("a")
	if !sentry.Flush(10 * time.Minute) {
		return errors.New("not delivered")
	}
	return nil
}
