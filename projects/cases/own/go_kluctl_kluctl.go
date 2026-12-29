// kluctl/kluctl: list the tags of one image with the registry helper of the project.
package main

import (
	"context"
	"os"
	"strings"

	"github.com/kluctl/kluctl/v2/pkg/registries"
)

func main() {
	helper := registries.NewRegistryHelper(context.Background())
	if _, err := helper.ListImageTags(strings.TrimPrefix(os.Getenv("SERVICE_URL"), "http://") + "/abc"); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
