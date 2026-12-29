package main

import (
	"fmt"

	sendgrid "MODULE"
	"MODULE/helpers/mail"
)

func call(url string, write bool) error {
	client := sendgrid.NewSendClient("x")
	client.BaseURL = url + "/v3/mail/send"
	from, to := mail.NewEmail("a", "a@example.com"), mail.NewEmail("b", "b@example.com")
	response, err := client.Send(mail.NewSingleEmail(from, "a", to, "b", "c"))
	if err == nil && response.StatusCode >= 400 {
		return fmt.Errorf("HTTP %d", response.StatusCode)
	}
	return err
}
