package main

import (
	"MODULE/kubernetes"
	"MODULE/rest"
	core "k8s.io/api/core/v1"
	meta "k8s.io/apimachinery/pkg/apis/meta/v1"
)

func call(url string, write bool) error {
	client, err := kubernetes.NewForConfig(&rest.Config{Host: url})
	if err != nil {
		return err
	}
	namespaces := client.CoreV1().Namespaces()
	if write {
		space := &core.Namespace{ObjectMeta: meta.ObjectMeta{Name: "a"}}
		_, err = namespaces.Create(space)
	} else {
		_, err = namespaces.List(meta.ListOptions{})
	}
	return err
}
