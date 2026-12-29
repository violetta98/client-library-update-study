// blackrock/axis (Argo Events): execute the Slack trigger of the project, which lists the channels, joins one and posts.
// The address is fixed in the project, so only the host is changed on the way out; the default transport itself stays.
package main

import (
	"io/ioutil"
	"net/http"
	"os"
	"strconv"
	"strings"

	"go.uber.org/zap"
	corev1 "k8s.io/api/core/v1"

	"github.com/argoproj/argo-events/pkg/apis/sensor/v1alpha1"
	"github.com/argoproj/argo-events/sensors/triggers/slack"
)

type host struct{ next http.RoundTripper }

func (h host) RoundTrip(r *http.Request) (*http.Response, error) {
	r = r.Clone(r.Context())
	r.URL.Scheme, r.URL.Host = "http", strings.TrimPrefix(os.Getenv("SERVICE_URL"), "http://")
	return h.next.RoundTrip(r)
}

func main() {
	http.DefaultTransport = host{http.DefaultTransport}
	// The project reads the token from a mounted secret.
	os.MkdirAll("/argo-events/secrets/slack", 0755)
	// contract.py starts several programs at once: rename, so that none reads a half-written file.
	name := "/argo-events/secrets/slack/" + strconv.Itoa(os.Getpid())
	ioutil.WriteFile(name, []byte("x"), 0644)
	os.Rename(name, "/argo-events/secrets/slack/token")
	token := &corev1.SecretKeySelector{LocalObjectReference: corev1.LocalObjectReference{Name: "slack"}, Key: "token"}
	settings := &v1alpha1.SlackTrigger{SlackToken: token, Channel: "a", Message: "b"}
	trigger, err := slack.NewSlackTrigger(&v1alpha1.Sensor{}, &v1alpha1.Trigger{Template: &v1alpha1.TriggerTemplate{Slack: settings}}, zap.NewNop(), &http.Client{})
	if err != nil {
		panic(err)
	}
	if _, err := trigger.Execute(nil, settings); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
