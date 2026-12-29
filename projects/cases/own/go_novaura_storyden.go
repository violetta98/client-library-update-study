// novaura/storyden: build the SMS sender of the project, which first asks Twilio for the account.
// The address is fixed in the library, so only the host is changed on the way out; the default transport itself stays.
package main

import (
	"net/http"
	"os"
	"strings"

	"github.com/Southclaws/storyden/internal/config"
	"github.com/Southclaws/storyden/internal/sms"
	"go.uber.org/fx"
	"go.uber.org/zap"
)

type host struct{ next http.RoundTripper }

func (h host) RoundTrip(r *http.Request) (*http.Response, error) {
	r = r.Clone(r.Context())
	r.URL.Scheme, r.URL.Host = "http", strings.TrimPrefix(os.Getenv("SERVICE_URL"), "http://")
	return h.next.RoundTrip(r)
}

func main() {
	http.DefaultTransport = host{http.DefaultTransport}
	os.Setenv("TWILIO_ENABLED", "true")
	os.Setenv("TWILIO_ACCOUNT_SID", "AC00000000000000000000000000000000")
	os.Setenv("TWILIO_AUTH_TOKEN", "x")
	os.Setenv("TWILIO_PHONE_NUMBER", "+2")
	app := fx.New(fx.NopLogger, fx.Supply(config.Config{Production: true}), fx.Provide(zap.NewNop), sms.Build(), fx.Invoke(func(sms.Sender) {}))
	if err := app.Err(); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
