package main

import (
	"os"
	"strconv"
	"time"

	vault "MODULE"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	config := vault.DefaultConfig()
	config.Address = url
	config.Timeout = 5 * time.Second // for the call with all its retries
	config.MaxRetries = retries()
	client, err := vault.NewClient(config)
	if err != nil {
		return err
	}
	client.SetToken("x")
	if write {
		_, err = client.Logical().Write("secret/a", map[string]interface{}{"a": "b"})
	} else {
		_, err = client.Logical().Read("secret/a")
	}
	return err
}
