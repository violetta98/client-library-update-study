package main

import (
	"context"

	openai "MODULE"
	"MODULE/option"
)

func call(url string, write bool) error {
	ctx := context.Background()
	// New versions refuse a key over plain HTTP unless this option is set.
	client := openai.NewClient(option.WithAPIKey("x"), option.WithBaseURL(url+"/"), option.WithUnsafeAllowHTTP())
	var err error
	if write {
		_, err = client.Chat.Completions.New(ctx, openai.ChatCompletionNewParams{
			Model:    "m",
			Messages: []openai.ChatCompletionMessageParamUnion{openai.UserMessage("a")},
		})
	} else {
		_, err = client.Models.List(ctx)
	}
	return err
}
