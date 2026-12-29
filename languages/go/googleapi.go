package main

import (
	"context"

	"MODULE/drive/v3"
	"MODULE/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	service, err := drive.NewService(ctx, option.WithEndpoint(url+"/"), option.WithAPIKey("x"))
	if err != nil {
		return err
	}
	if write {
		_, err = service.Files.Create(&drive.File{Name: "a"}).Do()
	} else {
		_, err = service.Files.List().Do()
	}
	return err
}
