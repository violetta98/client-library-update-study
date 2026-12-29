package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := bot.New("1:x", bot.WithServerURL(url))
	if err != nil {
		return err
	}
	if write {
		_, err = client.SendMessage(ctx, &bot.SendMessageParams{ChatID: 1, Text: "a"})
	} else {
		_, err = client.GetChat(ctx, &bot.GetChatParams{ChatID: 1})
	}
	return err
}
