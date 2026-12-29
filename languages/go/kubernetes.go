package main

import (
	"context"

	"MODULE/kubernetes"
	"MODULE/rest"
	core "k8s.io/api/core/v1"
	meta "k8s.io/apimachinery/pkg/apis/meta/v1"
)

func call(url string, write bool) error {
	ctx := context.Background()
	client, err := kubernetes.NewForConfig(&rest.Config{Host: url})
	if err != nil {
		return err
	}
	namespaces := client.CoreV1().Namespaces()
	if write {
		space := &core.Namespace{ObjectMeta: meta.ObjectMeta{Name: "a"}}
		_, err = namespaces.Create(ctx, space, meta.CreateOptions{})
	} else {
		_, err = namespaces.List(ctx, meta.ListOptions{})
	}
	return err
}
