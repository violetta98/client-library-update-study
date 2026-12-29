// k8sgpt-ai/k8sgpt: ask the default AI backend of the project one question (model and temperature are the defaults of "k8sgpt auth add").
package main

import (
	"context"
	"os"

	"github.com/k8sgpt-ai/k8sgpt/pkg/ai"
)

func main() {
	client := ai.NewClient("openai")
	provider := ai.AIProvider{Name: "openai", Model: "gpt-3.5-turbo", Temperature: 0.7, Password: "x", BaseURL: os.Getenv("SERVICE_URL")}
	if err := client.Configure(&provider); err != nil {
		panic(err)
	}
	if _, err := client.GetCompletion(context.Background(), "a"); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
