package main

import (
	"context"

	"MODULE"
)

func call(url string, write bool) error {
	ctx := context.Background()
	bot, err := telego.NewBot("123456789:aaaabbbbccccddddeeeeffffgggghhhhiii", telego.WithAPIServer(url))
	if err != nil {
		return err
	}
	if write {
		_, err = bot.SendMessage(ctx, &telego.SendMessageParams{ChatID: telego.ChatID{ID: 1}, Text: "a"})
	} else {
		_, err = bot.GetChat(ctx, &telego.GetChatParams{ChatID: telego.ChatID{ID: 1}})
	}
	return err
}
