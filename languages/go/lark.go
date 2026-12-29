package main

import (
	"context"
	"errors"

	lark "MODULE"
	larkim "MODULE/service/im/v1"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client := lark.NewClient("a", "x", lark.WithOpenBaseUrl(url))
	if write {
		body := larkim.NewCreateMessageReqBodyBuilder().ReceiveId("a").MsgType("text").Content(`{"text":"b"}`).Build()
		response, err := client.Im.Message.Create(ctx, larkim.NewCreateMessageReqBuilder().ReceiveIdType("open_id").Body(body).Build())
		if err == nil && !response.Success() {
			return errors.New(response.Msg)
		}
		return err
	}
	response, err := client.Im.Message.Get(ctx, larkim.NewGetMessageReqBuilder().MessageId("1").Build())
	if err == nil && !response.Success() {
		return errors.New(response.Msg)
	}
	return err
}
