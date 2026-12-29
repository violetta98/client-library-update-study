package main

import (
	"MODULE"
)

func call(url string, write bool) error {
	client := slack.New("x", slack.OptionAPIURL(url+"/"))
	var err error
	if write {
		_, _, err = client.PostMessage("a", slack.MsgOptionText("b", false))
	} else {
		_, _, err = client.GetConversations(&slack.GetConversationsParameters{})
	}
	return err
}
