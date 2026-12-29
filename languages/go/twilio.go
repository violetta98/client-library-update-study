package main

import (
	"net/http"
	neturl "net/url"
	"strings"

	twilio "MODULE"
	"MODULE/client"
	openapi "MODULE/rest/api/v2010"
)

// The address is fixed in the library, so its own HTTP client is wrapped to change the host.
type local struct {
	*client.Client
	url string
}

func (l *local) SendRequest(method string, address string, data neturl.Values, headers map[string]interface{}, body ...byte) (*http.Response, error) {
	address = strings.Replace(address, "https://api.twilio.com", l.url, 1)
	return l.Client.SendRequest(method, address, data, headers, body...)
}

func call(url string, write bool) error {
	base := &client.Client{Credentials: client.NewCredentials("AC00000000000000000000000000000000", "x")}
	base.SetAccountSid("AC00000000000000000000000000000000")
	api := twilio.NewRestClientWithParams(twilio.ClientParams{Client: &local{base, url}}).Api
	var err error
	if write {
		params := &openapi.CreateMessageParams{}
		params.SetTo("+1").SetFrom("+2").SetBody("a")
		_, err = api.CreateMessage(params)
	} else {
		_, err = api.FetchMessage("SM1", &openapi.FetchMessageParams{})
	}
	return err
}
