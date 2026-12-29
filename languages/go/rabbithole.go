package main

import (
	"errors"

	rabbithole "MODULE"
)

func call(url string, write bool) error {
	client, err := rabbithole.NewClient(url, "u", "p")
	if err != nil {
		return err
	}
	if !write {
		_, err = client.GetVhost("a")
		return err
	}
	response, err := client.PutVhost("a", rabbithole.VhostSettings{})
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if response.StatusCode >= 400 {
		return errors.New(response.Status)
	}
	return nil
}
