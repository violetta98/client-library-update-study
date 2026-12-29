package main

import (
	"bytes"
	"context"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE/content"
	"MODULE/registry/remote"
	"MODULE/registry/remote/auth"
	"MODULE/registry/remote/retry"
	ocispec "github.com/opencontainers/image-spec/specs-go/v1"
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
	repository, err := remote.NewRepository(strings.TrimPrefix(url, "http://") + "/a")
	if err != nil {
		return err
	}
	repository.PlainHTTP = true
	base := http.DefaultTransport.(*http.Transport).Clone()
	base.ResponseHeaderTimeout = 5 * time.Second
	policy := *retry.DefaultPolicy.(*retry.GenericPolicy)
	policy.MaxRetry = retries()
	transport := &retry.Transport{Base: base, Policy: func() retry.Policy { return &policy }}
	repository.Client = &auth.Client{
		Client: &http.Client{Transport: transport},
		Header: auth.DefaultClient.Header,
		Cache:  auth.DefaultCache,
	}
	if write {
		manifest := []byte("{}")
		description := content.NewDescriptorFromBytes(ocispec.MediaTypeImageManifest, manifest)
		return repository.PushReference(ctx, description, bytes.NewReader(manifest), "latest")
	}
	_, err = repository.Resolve(ctx, "latest")
	return err
}
