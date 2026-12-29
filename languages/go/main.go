// Runs one read or one write and prints the outcome: app URL read|write.
package main

//go:debug default=go1.21

import (
	"encoding/json"
	"fmt"
	"os"
	"time"
)

func main() {
	start := time.Now()
	message := ""
	func() {
		defer func() {
			if r := recover(); r != nil {
				message = fmt.Sprint("panic: ", r)
			}
		}()
		if err := call(os.Args[1], os.Args[2] == "write"); err != nil {
			message = fmt.Sprintf("%T: %v", err, err)
		}
	}()
	if len(message) > 300 {
		message = message[:300]
	}
	line, _ := json.Marshal(map[string]any{
		"start": float64(start.UnixMilli()) / 1000, "seconds": time.Since(start).Seconds(), "error": message,
	})
	fmt.Println("\n@@" + string(line))
	os.Exit(0)
}
