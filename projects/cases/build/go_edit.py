"""The limits, written into a copy of each Go project: go_edit.py PROJECT FOLDER. The result is saved as go_PROJECT.patch."""
import sys
from pathlib import Path

TIME = '\t"time"\n'
EDITS = {
    "k8sgpt-ai_k8sgpt": ("pkg/ai/openai.go", [
        ('\t"errors"\n', '\t"errors"\n\t"net/http"\n' + TIME),
        ('\tdefaultConfig := openai.DefaultConfig(token)\n',
         '\tdefaultConfig := openai.DefaultConfig(token)\n\tdefaultConfig.HTTPClient = &http.Client{Timeout: 5 * time.Second}\n')]),
    "hetznercloud_cli": ("internal/state/state.go", [
        ('\t"io"\n\t"os"\n\t"strings"\n', '\t"io"\n\t"net/http"\n\t"os"\n\t"strings"\n' + TIME),
        ('\t\thcloud.WithApplication("hcloud-cli", version.Version),\n',
         '\t\thcloud.WithApplication("hcloud-cli", version.Version),\n'
         '\t\thcloud.WithHTTPClient(&http.Client{Timeout: 5 * time.Second}),\n'
         '\t\thcloud.WithRetryOpts(hcloud.RetryOpts{MaxRetries: 2}),\n')]),
    "novaura_storyden": ("internal/sms/twilio.go", [
        ('\t"fmt"\n', '\t"fmt"\n' + TIME),
        ('\t\tPassword: pc.AuthToken,\n\t})\n', '\t\tPassword: pc.AuthToken,\n\t})\n\tclient.SetTimeout(5 * time.Second)\n')]),
    "strelov1_freehire": ("internal/application/mailingest/source_ses.go", [
        ('\t"log"\n\n', '\t"log"\n' + TIME + '\n\tawshttp "github.com/aws/aws-sdk-go-v2/aws/transport/http"\n'),
        ('awsconfig.LoadDefaultConfig(ctx, awsconfig.WithRegion(region))',
         'awsconfig.LoadDefaultConfig(ctx, awsconfig.WithRegion(region),\n'
         '\t\tawsconfig.WithRetryMaxAttempts(3),\n'
         '\t\tawsconfig.WithHTTPClient(awshttp.NewBuildableClient().WithTimeout(5*time.Second)))')]),
    "blackrock_axis": ("sensors/triggers/slack/slack.go", [
        ('\t"strings"\n', '\t"strings"\n' + TIME),
        ('slack.OptionDebug(true))', 'slack.OptionDebug(true), slack.OptionHTTPClient(&http.Client{Timeout: 5 * time.Second}))')]),
    "thomaspoignant_go-feature-flag": ("exporter/sqsexporter/exporter.go", [
        ('\t"github.com/aws/aws-sdk-go-v2/aws"\n',
         '\t"github.com/aws/aws-sdk-go-v2/aws"\n\tawshttp "github.com/aws/aws-sdk-go-v2/aws/transport/http"\n'),
        ('\t"sync"\n', '\t"sync"\n' + TIME),
        ('config.LoadDefaultConfig(ctx)',  # one attempt: SendMessage is a write
         'config.LoadDefaultConfig(ctx, config.WithRetryMaxAttempts(1),\n'
         '\t\t\tconfig.WithHTTPClient(awshttp.NewBuildableClient().WithTimeout(5*time.Second)))')]),
    # First version: the documented option for retries.
    "kyverno_kyverno.first": ("pkg/registryclient/client.go", [
        ('\t\tExpectContinueTimeout: 1 * time.Second,\n', '\t\tExpectContinueTimeout: 1 * time.Second,\n\t\tResponseHeaderTimeout: 5 * time.Second,\n'),
        ('gcrremote.Get(parsedRef, gcrremote.WithAuthFromKeychain(c.keychain), gcrremote.WithContext(ctx))',
         'gcrremote.Get(parsedRef, gcrremote.WithAuthFromKeychain(c.keychain), gcrremote.WithContext(ctx),\n'
         '\t\tgcrremote.WithTransport(c.transport),\n'
         '\t\tgcrremote.WithRetryBackoff(gcrremote.Backoff{Duration: 100 * time.Millisecond, Factor: 3, Jitter: 0.1, Steps: 3}))')]),
    "kyverno_kyverno": ("pkg/registryclient/client.go", [
        ('\t\tExpectContinueTimeout: 1 * time.Second,\n', '\t\tExpectContinueTimeout: 1 * time.Second,\n\t\tResponseHeaderTimeout: 5 * time.Second,\n'),
        ('\tgcrremote "github.com/google/go-containerregistry/pkg/v1/remote"\n',
         '\tgcrremote "github.com/google/go-containerregistry/pkg/v1/remote"\n\t"github.com/google/go-containerregistry/pkg/v1/remote/transport"\n'),
        ('\tdesc, err := gcrremote.Get(parsedRef, gcrremote.WithAuthFromKeychain(c.keychain), gcrremote.WithContext(ctx))\n',
         '\trepo := parsedRef.Context()\n'
         '\tauth, err := c.keychain.Resolve(repo)\n'
         '\tif err != nil {\n'
         '\t\treturn nil, fmt.Errorf("failed to resolve credentials for: %s, error: %v", imageRef, err)\n'
         '\t}\n'
         '\tretrying := transport.NewRetry(c.transport,\n'
         '\t\ttransport.WithRetryBackoff(transport.Backoff{Duration: 100 * time.Millisecond, Factor: 3, Jitter: 0.1, Steps: 3}))\n'
         '\troundTripper, err := transport.NewWithContext(ctx, repo.Registry, auth, retrying, []string{repo.Scope(transport.PullScope)})\n'
         '\tif err != nil {\n'
         '\t\treturn nil, fmt.Errorf("failed to connect to the registry of: %s, error: %v", imageRef, err)\n'
         '\t}\n'
         '\tdesc, err := gcrremote.Get(parsedRef, gcrremote.WithTransport(roundTripper), gcrremote.WithContext(ctx))\n')]),
}

name, folder = sys.argv[1:]
file, edits = EDITS[name]
path = Path(folder) / file
text = path.read_text()
for before, after in edits:
    assert text.count(before) == 1, (file, before, text.count(before))
    text = text.replace(before, after)
path.write_text(text)
