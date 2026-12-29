package main

import (
	"context"

	anthropic "MODULE"
	"MODULE/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := anthropic.NewClient(option.WithAPIKey("x"), option.WithBaseURL(url+"/"))
	var err error
	if write {
		_, err = client.Messages.New(ctx, anthropic.MessageNewParams{
			Model:     "m",
			MaxTokens: 1,
			Messages:  []anthropic.MessageParam{anthropic.NewUserMessage(anthropic.NewTextBlock("a"))},
		})
	} else {
		_, err = client.Models.List(ctx, anthropic.ModelListParams{})
	}
	return err
}
