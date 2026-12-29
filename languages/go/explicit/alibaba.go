package main

import (
	"os"
	"strconv"
	"strings"
	"time"

	"MODULE/sdk"
	"MODULE/sdk/auth/credentials"
	"MODULE/sdk/requests"
)

// retries is 2, or the number in the environment variable RETRIES.
func retries() int {
	if number, err := strconv.Atoi(os.Getenv("RETRIES")); err == nil {
		return number
	}
	return 2
}

func call(url string, write bool) error {
	config := sdk.NewConfig().WithTimeout(5 * time.Second).WithAutoRetry(retries() > 0).WithMaxRetryTime(retries())
	client, err := sdk.NewClientWithOptions("cn-hangzhou", config, credentials.NewAccessKeyCredential("x", "y"))
	if err != nil {
		return err
	}
	request := requests.NewCommonRequest()
	request.Domain = strings.TrimPrefix(url, "http://")
	request.Version = "2014-05-26"
	request.ApiName = "DescribeRegions"
	request.Method = "GET"
	if write {
		request.ApiName = "CreateVpc"
		request.Method = "POST"
	}
	_, err = client.ProcessCommonRequest(request)
	return err
}
