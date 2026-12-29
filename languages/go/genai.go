package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := genai.NewClient(ctx, &genai.ClientConfig{
		APIKey:      "x",
		Backend:     genai.BackendGeminiAPI,
		HTTPOptions: genai.HTTPOptions{BaseURL: url},
	})
	if err != nil {
		return err
	}
	if write {
		_, err = client.Models.GenerateContent(ctx, "m", genai.Text("a"), nil)
	} else {
		_, err = client.Models.List(ctx, nil)
	}
	return err
}
