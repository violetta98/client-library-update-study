// future-architect/vuls: store one scan report in S3 with the writer of the project.
package main

import (
	"os"

	"github.com/future-architect/vuls/config"
	"github.com/future-architect/vuls/models"
	"github.com/future-architect/vuls/reporter"
)

func main() {
	aws := config.AWSConf{S3Endpoint: os.Getenv("SERVICE_URL"), Region: "us-east-1", CredentialProvider: "anonymous", S3Bucket: "b", S3UsePathStyle: true}
	if err := (reporter.S3Writer{FormatJSON: true, AWSConf: aws}).Write(models.ScanResult{ServerName: "a"}); err != nil {
		println(err.Error())
		os.Exit(1)
	}
}
