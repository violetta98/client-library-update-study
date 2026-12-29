"""Successful responses. Many clients check the answer, so each gets the fields it needs."""
import json

T = "2026-01-01T00:00:00Z"
UUID = "11111111-1111-1111-1111-111111111111"
DEFAULT = {
    "ok": True, "id": "1", "name": "a", "object": "list", "data": [], "items": [], "results": [],
    "models": [], "status": "ok", "value": [], "result": {}, "created_at": T,
}
USER = {"id": UUID, "app_metadata": {}, "user_metadata": {}, "aud": "a", "created_at": T, "email": "a@example.com"}


def dumps(value):
    return value if isinstance(value, bytes) else json.dumps(value).encode()


def body_for(library):
    """Return the response body: bytes, or a function of method and path."""
    choices = BODIES.get(library, DEFAULT)
    if isinstance(choices, list):
        def choose(method, path):
            for part, value in choices:
                if part in f"{method} {path} ":
                    return dumps(value)
            return dumps(DEFAULT)
        return choose
    return dumps(choices)


def status_for(library):
    """Some clients accept only 201 for a write."""
    created = library in CREATED
    if library == "influxdb-client":
        return lambda method, path: 204 if method == "POST" else 200
    return lambda method, path: 201 if created and method in ("POST", "PUT") else 200


def headers_for(library):
    return HEADERS.get(library, {})


CHAT = {"id": "1", "object": "chat.completion", "created": 1, "model": "m", "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "a"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
SEARCH = {"version": {"number": "8.0.0", "build_flavor": "default"}, "tagline": "You Know, for Search", "_index": "a", "_id": "1", "found": True, "_source": {}, "result": "created"}
BODIES = {
    # pilot libraries
    "openai": [("/chat", CHAT), ("", {"object": "list", "data": []})],
    "groq": [("/chat", CHAT), ("", {"object": "list", "data": []})],
    "mistralai": [("/chat", CHAT), ("", {"object": "list", "data": []})],
    "anthropic": [("/messages", {"id": "1", "type": "message", "role": "assistant", "model": "m", "content": [{"type": "text", "text": "a"}],
                                 "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}),
                  ("", {"data": [], "has_more": False, "first_id": None, "last_id": None})],
    "cohere": [("/chat", {"text": "a", "generation_id": "1", "response_id": "1"}), ("", {"models": []})],
    "elasticsearch": SEARCH, "opensearch-py": SEARCH, "azure-storage-blob": b"",
    "pygithub": {"login": "a", "id": 1, "url": "/users/a"},
    "kubernetes": [("GET", {"kind": "NamespaceList", "items": [], "metadata": {}}), ("POST", {"kind": "Namespace", "metadata": {"name": "a"}})],
    "docker": [("GET", {"Volumes": [], "Warnings": []}), ("POST", {"Name": "a"})],
    "qdrant-client": [("DELETE", {"result": True, "status": "ok", "time": 0.1}), ("/collections", {"result": {"collections": []}, "status": "ok", "time": 0.1}),
                      ("", {"title": "qdrant", "version": "1.10.0"})],
    "postgrest": [("", [{"id": 1}])],
    "meilisearch": [("GET", {"results": [], "offset": 0, "limit": 20, "total": 0}),
                    ("POST", {"taskUid": 1, "indexUid": "a", "status": "enqueued", "type": "indexCreation", "enqueuedAt": "2026-01-01T00:00:00.000000Z", "uid": "a", "name": "a", "primaryKey": None})],
    "influxdb-client": [("GET", {"buckets": []}), ("POST", b"")],
    "huggingface-hub": [("POST", {"url": "https://huggingface.co/a/b", "name": "a/b", "id": "1"}), ("", b"a")],
    "google-cloud-storage": {"kind": "storage#bucket", "id": "b", "name": "b", "bucket": "b"},
    "botocore": b"",
    "azure-cosmos": [("/dbs", {"Databases": [], "id": "a", "_rid": "a"}),
                     ("GET /", {"writableLocations": [], "readableLocations": [], "enableMultipleWriteLocations": False,
                                "userConsistencyPolicy": {"defaultConsistencyLevel": "Session"}})],
    "azure-data-tables": [("POST /Tables", {"TableName": "abc"})],
    "azure-storage-file-datalake": [("", b'<?xml version="1.0"?><EnumerationResults><Containers/><NextMarker/></EnumerationResults>')],
    "azure-storage-queue": [("POST", b'<?xml version="1.0"?><QueueMessagesList><QueueMessage><MessageId>1</MessageId>'
                                     b"<PopReceipt>a</PopReceipt></QueueMessage></QueueMessagesList>"), ("", b"")],
    "chromadb": [("/databases/default_database ", {"id": UUID, "name": "default_database", "tenant": "default_tenant"}),
                 ("/tenants/default_tenant ", {"name": "default_tenant"}), ("/identity", {"user_id": "u", "tenant": "default_tenant", "databases": ["default_database"]}),
                 ("GET /api/v1/collections", []), ("GET /api/v2/tenants/default_tenant/databases/default_database/collections", []),
                 ("collections", {"id": UUID, "name": "abc", "metadata": None, "dimension": None, "tenant": "default_tenant",
                                  "database": "default_database", "version": 0, "log_position": 0, "configuration_json": {}}),
                 ("/pre-flight", {"max_batch_size": 100}), ("/version", "1.0.0")],
    "datadog-api-client": [("/monitor", []), ("/events", {"status": "ok"})],
    "e2b": [("GET", []), ("POST", {"sandboxID": "s", "sandboxId": "s", "templateID": "t", "clientID": "c", "envdVersion": "0.4.0",
                                   "envdAccessToken": "x", "domain": None})],
    "firecrawl-py": {"success": True, "data": {"markdown": "a", "metadata": {}}},
    "google-cloud-bigquery": [("POST", {"datasetReference": {"projectId": "p", "datasetId": "d"}, "id": "p:d"}), ("GET", {"datasets": []})],
    "google-cloud-translate": [("", {"data": {"languages": [], "translations": [{"translatedText": "a", "detectedSourceLanguage": "en"}]}})],
    "gradio-client": [("/info", {"named_endpoints": {}, "unnamed_endpoints": {}}),
                      ("/config", {"version": "4.0.0", "dependencies": [], "components": [], "protocol": "sse_v3", "space_id": None})],
    "jira": {"id": "1", "key": "A-1", "fields": {}},
    "langsmith": [("GET /info", {"version": "0.1", "batch_ingest_config": {}}), ("GET", []),
                  ("POST", {"id": UUID, "name": "a", "created_at": T, "tenant_id": UUID})],
    "launchdarkly-server-sdk": [("", {"flags": {}, "segments": {}})],
    "livekit-api": b"",
    "looker-sdk": [("/login", {"access_token": "x", "token_type": "Bearer", "expires_in": 3600}),
                   ("/queries", {"model": "m", "view": "v", "id": "1"}), ("/user", {"id": "1"})],
    "mixpanel": {"status": 1, "error": None},
    "opencensus-ext-azure": {"itemsReceived": 1, "itemsAccepted": 1, "errors": []},
    "pinecone": [("GET", {"indexes": []}), ("POST", {"name": "a", "dimension": 2, "metric": "cosine", "host": "h", "vector_type": "dense",
                 "schema": {"fields": {}}, "deployment": {"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"}, "deletion_protection": "disabled", "tags": {},
                 "spec": {"serverless": {"cloud": "aws", "region": "us-east-1"}}, "status": {"ready": True, "state": "Ready"}})],
    "posthog": [("/analytics/events", {"status": "ok", "results": {}}), ("", {"status": 1, "featureFlags": {}, "flags": {}})],
    "pyiceberg": [("/config", {"defaults": {}, "overrides": {}}), ("", {"namespaces": [], "namespace": ["a"], "properties": {}})],
    "python-telegram-bot": [("/getMe", {"ok": True, "result": {"id": 1, "is_bot": True, "first_name": "a", "username": "a"}}),
                            ("", {"ok": True, "result": {"message_id": 1, "date": 1767225600, "chat": {"id": 1, "type": "private"}}})],
    "storage3": [("GET", []), ("POST", {"name": "a"})],
    "supabase-auth": [("/user", USER), ("", {"access_token": "x", "refresh_token": "y", "token_type": "bearer", "expires_in": 3600, "user": USER})],
    "svix": [("GET", {"data": [], "done": True, "iterator": None}),
             ("POST", {"id": "1", "name": "a", "metadata": {}, "createdAt": T, "updatedAt": T})],
    "trino": {"id": "q", "infoUri": "http://127.0.0.1/", "columns": [{"name": "a", "type": "integer", "typeSignature": {"rawType": "integer", "arguments": []}}],
              "data": [[1]], "stats": {"state": "FINISHED"}, "warnings": []},
    "twilio": [("GET", {"messages": [], "page": 0, "next_page_uri": None}), ("", {"sid": "SM1"})],
    "voyageai": {"object": "list", "data": [{"object": "embedding", "embedding": [0.1], "index": 0}], "model": "m", "usage": {"total_tokens": 1}},
    "web3": {"jsonrpc": "2.0", "id": 0, "result": "0x1"},
    "workos": [("GET", {"object": "list", "data": [], "list_metadata": {"before": None, "after": None}}),
               ("POST", {"object": "organization", "id": "1", "name": "a", "domains": [], "metadata": {}, "external_id": None,
                         "allow_profiles_outside_organization": False, "created_at": T, "updated_at": T})],
}
CREATED = {"azure-storage-blob", "azure-storage-queue", "azure-storage-file-datalake", "azure-storage-file-share", "azure-data-tables", "e2b"}
HEADERS = {
    "elasticsearch": {"X-Elastic-Product": "Elasticsearch"},
    "azure-storage-blob": {"ETag": '"a"', "Last-Modified": "Sun, 27 Dec 2026 10:00:00 GMT"},
    "huggingface-hub": {"ETag": '"abc"', "X-Repo-Commit": "a" * 40},
    "botocore": {"ETag": '"a"', "Content-Type": "binary/octet-stream"},
    "azure-storage-queue": {"Content-Type": "application/xml", "x-ms-approximate-messages-count": "0"},
    "azure-storage-file-datalake": {"Content-Type": "application/xml", "ETag": '"a"', "Last-Modified": "Sun, 27 Dec 2026 10:00:00 GMT"},
    "azure-storage-file-share": {"ETag": '"a"', "Last-Modified": "Sun, 27 Dec 2026 10:00:00 GMT"},
    "livekit-api": {"Content-Type": "application/protobuf"},
    "minio": {"ETag": '"a"'},
}
