# hetznercloud/cli: the project's command that lists the servers. Build before: go build -o /tmp/case ./cmd/hcloud
HCLOUD_TOKEN=x HCLOUD_ENDPOINT="$SERVICE_URL/v1" exec /tmp/case server list
