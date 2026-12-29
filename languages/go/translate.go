package main

import (
	"context"

	"MODULE"
	"golang.org/x/text/language"
	"google.golang.org/api/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := translate.NewClient(ctx, option.WithEndpoint(url+"/"), option.WithoutAuthentication())
	if err != nil {
		return err
	}
	if write {
		_, err = client.Translate(ctx, []string{"a"}, language.German, nil)
	} else {
		_, err = client.SupportedLanguages(ctx, language.English)
	}
	return err
}
