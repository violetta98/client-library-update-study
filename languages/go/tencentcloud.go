package main

import (
	"strings"

	"MODULE/tencentcloud/common"
	tchttp "MODULE/tencentcloud/common/http"
	"MODULE/tencentcloud/common/profile"
)

func call(url string, write bool) error {
	settings := profile.NewClientProfile()
	settings.HttpProfile.Scheme = "HTTP"
	settings.HttpProfile.Endpoint = strings.TrimPrefix(url, "http://")
	client := common.NewCommonClient(common.NewCredential("x", "y"), "ap-guangzhou", settings)
	action := "DescribeZones"
	if write {
		action = "StartInstances"
	}
	request := tchttp.NewCommonRequest("cvm", "2017-03-12", action)
	if err := request.SetActionParameters(map[string]interface{}{}); err != nil {
		return err
	}
	return client.Send(request, tchttp.NewCommonResponse())
}
