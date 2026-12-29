package main

import (
	"MODULE"
)

func call(url string, write bool) error {
	discordgo.EndpointUsers = url + "/users/"
	discordgo.EndpointChannels = url + "/channels/"
	session, err := discordgo.New("Bot x")
	if err != nil {
		return err
	}
	if write {
		_, err = session.ChannelMessageSend("1", "a")
	} else {
		_, err = session.User("@me")
	}
	return err
}
