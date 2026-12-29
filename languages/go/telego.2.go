package main

import (
	"MODULE"
)

func call(url string, write bool) error {
	bot, err := telego.NewBot("123456789:aaaabbbbccccddddeeeeffffgggghhhhiii", telego.WithAPIServer(url))
	if err != nil {
		return err
	}
	if write {
		_, err = bot.SendMessage(&telego.SendMessageParams{ChatID: telego.ChatID{ID: 1}, Text: "a"})
	} else {
		_, err = bot.GetChat(&telego.GetChatParams{ChatID: telego.ChatID{ID: 1}})
	}
	return err
}
