package main

import (
	"context"
	"net/http"

	"MODULE/runtime"
)

func call(url string, write bool) error {
	method := http.MethodGet
	if write {
		method = http.MethodPost
	}
	request, err := runtime.NewRequest(context.Background(), method, url+"/item")
	if err != nil {
		return err
	}
	if write {
		if err := runtime.MarshalAsJSON(request, map[string]int{"a": 1}); err != nil {
			return err
		}
	}
	pipeline := runtime.NewPipeline("study", "v1.0.0", runtime.PipelineOptions{}, nil)
	response, err := pipeline.Do(request)
	if err != nil {
		return err
	}
	defer response.Body.Close()
	if !runtime.HasStatusCode(response, http.StatusOK) {
		return runtime.NewResponseError(response)
	}
	return nil
}
