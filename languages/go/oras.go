package main

import (
	"bytes"
	"context"
	"strings"

	"MODULE/content"
	"MODULE/registry/remote"
	ocispec "github.com/opencontainers/image-spec/specs-go/v1"
)

func call(url string, write bool) error {
	ctx := context.Background()
	repository, err := remote.NewRepository(strings.TrimPrefix(url, "http://") + "/a")
	if err != nil {
		return err
	}
	repository.PlainHTTP = true
	if write {
		manifest := []byte("{}")
		description := content.NewDescriptorFromBytes(ocispec.MediaTypeImageManifest, manifest)
		return repository.PushReference(ctx, description, bytes.NewReader(manifest), "latest")
	}
	_, err = repository.Resolve(ctx, "latest")
	return err
}
