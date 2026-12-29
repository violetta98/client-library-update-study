package main

import (
	"os"
	"strconv"
	"time"

	"MODULE"
	"github.com/valyala/fasthttp"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	client := &fasthttp.Client{ReadTimeout: 5 * time.Second, MaxIdemponentCallAttempts: retries() + 1} // counts the first attempt
	bot, err := telego.NewBot("123456789:aaaabbbbccccddddeeeeffffgggghhhhiii", telego.WithAPIServer(url), telego.WithFastHTTPClient(client))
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
