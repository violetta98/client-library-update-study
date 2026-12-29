package main

import (
	"context"

	openai "MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	config := openai.DefaultConfig("x")
	config.BaseURL = url
	client := openai.NewClientWithConfig(config)
	var err error
	if write {
		_, err = client.CreateChatCompletion(ctx, openai.ChatCompletionRequest{
			Model:    "gpt-3.5-turbo",
			Messages: []openai.ChatCompletionMessage{{Role: "user", Content: "a"}},
		})
	} else {
		_, err = client.ListModels(ctx)
	}
	return err
}
