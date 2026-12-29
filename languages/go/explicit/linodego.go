package main

import (
	"context"
	"net/http"
	"os"
	"strconv"
	"time"

	"MODULE"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := linodego.NewClient(&http.Client{Timeout: 5 * time.Second})
	if err != nil {
		return err
	}
	client.SetBaseURL(url)
	client.SetToken("x")
	client.SetRetryCount(retries() + 1) // counts all attempts in this version; with 0 nothing is sent
	if write {
		_, err = client.CreateSSHKey(ctx, linodego.SSHKeyCreateOptions{Label: "a", SSHKey: "b"})
	} else {
		_, err = client.GetSSHKey(ctx, 1)
	}
	return err
}
