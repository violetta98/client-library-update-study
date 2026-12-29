package main

import (
	"context"
	"crypto/rand"
	"crypto/rsa"
	"crypto/x509"
	"encoding/pem"

	"MODULE/common"
	"MODULE/identity"
)

// The client signs every request, so a throwaway key is made for the call.
func call(url string, write bool) error {
	ctx := context.Background()
	key, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		return err
	}
	block := &pem.Block{Type: "RSA PRIVATE KEY", Bytes: x509.MarshalPKCS1PrivateKey(key)}
	provider := common.NewRawConfigurationProvider("t", "u", "us-ashburn-1", "f", string(pem.EncodeToMemory(block)), nil)
	client, err := identity.NewIdentityClientWithConfigurationProvider(provider)
	if err != nil {
		return err
	}
	client.Host = url
	if write {
		_, err = client.CreateUser(ctx, identity.CreateUserRequest{CreateUserDetails: identity.CreateUserDetails{
			CompartmentId: common.String("t"), Name: common.String("a"), Description: common.String("b"),
		}})
	} else {
		_, err = client.GetUser(ctx, identity.GetUserRequest{UserId: common.String("1")})
	}
	return err
}
