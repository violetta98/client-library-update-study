// mosaxiv/clawlet: start the Telegram channel of the project and send one answer to a chat.
package main

import (
	"context"
	"os"
	"time"

	"github.com/mosaxiv/clawlet/bus"
	"github.com/mosaxiv/clawlet/channels/telegram"
	"github.com/mosaxiv/clawlet/config"
)

func main() {
	settings := config.Default().Channels.Telegram
	settings.Token, settings.BaseURL = "1:x", os.Getenv("SERVICE_URL")
	channel := telegram.New(settings, bus.New(64))
	go func() {
		if err := channel.Start(context.Background()); err != nil {
			println("start: " + err.Error())
			os.Exit(2)
		}
	}()
	for !channel.IsRunning() {
		time.Sleep(10 * time.Millisecond)
	}
	if err := channel.Send(context.Background(), bus.OutboundMessage{Channel: "telegram", ChatID: "1", Content: "a"}); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
