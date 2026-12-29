package main

import (
	"strings"

	"MODULE/sdk"
	"MODULE/sdk/requests"
)

func call(url string, write bool) error {
	client, err := sdk.NewClientWithAccessKey("cn-hangzhou", "x", "y")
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
