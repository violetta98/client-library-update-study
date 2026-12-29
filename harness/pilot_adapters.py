"""Adapters for the 28 Python libraries that were already in the pilot.

The calls are the same as in the pilot, except botocore, which now uses S3 instead of SQS.
"""
import asyncio
import os

GET, POST, PUT = "GET", "POST", "PUT"
PILOT_OPERATIONS = {
    "requests": (GET, "/item", POST, "/item"),
    "urllib3": (GET, "/item", POST, "/item"),
    "httpx": (GET, "/item", POST, "/item"),
    "aiohttp": (GET, "/item", POST, "/item"),
    "openai": (GET, "/models", POST, "/chat/completions"),
    "anthropic": (GET, "/models", POST, "/messages"),
    "groq": (GET, "/models", POST, "/chat/completions"),
    "cohere": (GET, "/models", POST, "/chat"),
    "mistralai": (GET, "/models", POST, "/chat/completions"),
    "stripe": (GET, "/customers", POST, "/customers"),
    "slack-sdk": ("GET|POST", "/conversations.list", POST, "/chat.postMessage"),
    "elasticsearch": (GET, "/a/", "POST|PUT", "/a/"),
    "opensearch-py": (GET, "/a/", "POST|PUT", "/a/"),
    "botocore": (GET, "/bucket/key", PUT, "/bucket/key"),
    "pygithub": (GET, "/users/", POST, "/item"),
    "python-gitlab": (GET, "/item", POST, "/item"),
    "hvac": (GET, "/v1/item", POST, "/v1/item"),
    "kubernetes": (GET, "/namespaces", POST, "/namespaces"),
    "docker": (GET, "/volumes", POST, "/volumes/create"),
    "qdrant-client": (GET, "/collections", "DELETE", "/collections/"),
    "meilisearch": (GET, "/indexes", POST, "/indexes"),
    "influxdb-client": (GET, "/buckets", POST, "/write"),
    "huggingface-hub": ("GET|HEAD", "/a/b/resolve/", POST, "/repos/create"),
    "google-cloud-storage": (GET, "/b/b", POST, "/upload/"),
    "azure-storage-blob": ("HEAD", "/acc/c/b", PUT, "/acc/c/b"),
    "datadog": (GET, "/monitor", POST, "/events"),
    "redis": ("GET", "", "INCR|INCRBY", ""),  # Redis commands instead of HTTP methods
    "notion-client": (GET, "/users", POST, "/pages"),
}
# HTTP status codes do not exist in the Redis protocol.
REDIS_FAULTS = ("ok", "reset", "stall", "once_reset")
CHAT = dict(model="m", messages=[{"role": "user", "content": "a"}])


def run_requests(url, write):
    import requests
    response = requests.post(url + "/item", json={}) if write else requests.get(url + "/item")
    response.raise_for_status()


def run_urllib3(url, write):
    import urllib3
    response = urllib3.PoolManager().request("POST" if write else "GET", url + "/item")
    if response.status >= 400:
        raise RuntimeError(f"HTTP {response.status}")


def run_httpx(url, write):
    import httpx
    response = httpx.post(url + "/item", json={"a": 1, "b": "c d"}) if write else httpx.get(url + "/item")
    response.raise_for_status()


def run_aiohttp(url, write):
    import aiohttp

    async def main():
        async with aiohttp.ClientSession() as session:
            call = session.post(url + "/item", json={}) if write else session.get(url + "/item")
            async with call as response:
                response.raise_for_status()
                await response.read()
    asyncio.run(main())


def run_openai(url, write):
    import openai
    if hasattr(openai, "OpenAI"):
        client = openai.OpenAI(api_key="x", base_url=url)
        return client.chat.completions.create(**CHAT) if write else client.models.list()
    openai.api_key, openai.api_base = "x", url
    return openai.ChatCompletion.create(**CHAT) if write else openai.Model.list()


def run_anthropic(url, write):
    import anthropic
    client = anthropic.Anthropic(api_key="x", base_url=url)
    client.messages.create(max_tokens=5, **CHAT) if write else client.models.list()


def run_groq(url, write):
    import groq
    client = groq.Groq(api_key="x", base_url=url)
    client.chat.completions.create(**CHAT) if write else client.models.list()


def run_cohere(url, write):
    import cohere
    try:
        client = cohere.Client("x", base_url=url)
    except TypeError:  # before 5.0 the parameter had another name
        client = cohere.Client("x", api_url=url)
    client.chat(message="a") if write else client.models.list()


def run_mistralai(url, write):
    try:
        from mistralai import Mistral
    except ImportError:
        import mistralai.client
        if hasattr(mistralai.client, "MistralClient"):  # before 1.0
            from mistralai.models.chat_completion import ChatMessage
            client = mistralai.client.MistralClient(api_key="x", endpoint=url)
            if write:
                return client.chat(model="m", messages=[ChatMessage(role="user", content="a")])
            return client.list_models()
        Mistral = mistralai.client.Mistral
    client = Mistral(api_key="x", server_url=url)
    client.chat.complete(**CHAT) if write else client.models.list()


def run_stripe(url, write):
    import stripe
    stripe.api_key, stripe.api_base = "x", url
    stripe.Customer.create(name="a") if write else stripe.Customer.list()


def run_slack_sdk(url, write):
    from slack_sdk import WebClient
    client = WebClient(token="x", base_url=url + "/")
    client.chat_postMessage(channel="a", text="b") if write else client.conversations_list()


def run_elasticsearch(url, write):
    import elasticsearch
    new = elasticsearch.__version__[0] >= 8
    client = elasticsearch.Elasticsearch(url if new else [url])
    if write:
        client.index(index="a", **{"document" if new else "body": {"a": 1}})
    else:
        client.get(index="a", id="1")


def run_opensearch_py(url, write):
    from opensearchpy import OpenSearch
    client = OpenSearch([url])
    client.index(index="a", body={"a": 1}) if write else client.get(index="a", id="1")


def run_botocore(url, write):
    import botocore.session
    client = botocore.session.get_session().create_client(
        "s3", region_name="us-east-1", endpoint_url=url, aws_access_key_id="x", aws_secret_access_key="y")
    if write:
        client.put_object(Bucket="bucket", Key="key", Body=b"a")
    else:
        client.get_object(Bucket="bucket", Key="key")


def run_pygithub(url, write):
    from github import Github
    client = Github("x", base_url=url)
    if write:
        client._Github__requester.requestJsonAndCheck("POST", "/item", input={})
    else:
        client.get_user("a")


def run_python_gitlab(url, write):
    import gitlab
    client = gitlab.Gitlab(url, private_token="x")
    client.http_post("/item") if write else client.http_get("/item")


def run_hvac(url, write):
    import hvac
    client = hvac.Client(url=url, token="x")
    client.adapter.post("/v1/item", json={}) if write else client.adapter.get("/v1/item")


def run_kubernetes(url, write):
    from kubernetes import client
    configuration = client.Configuration()
    configuration.host = url
    api = client.CoreV1Api(client.ApiClient(configuration))
    if write:
        api.create_namespace(client.V1Namespace(metadata=client.V1ObjectMeta(name="a")))
    else:
        api.list_namespace()


def run_docker(url, write):
    import docker
    client = docker.APIClient(base_url=url.replace("http", "tcp"), version="1.41")
    client.create_volume("a") if write else client.volumes()


def run_qdrant_client(url, write):
    from qdrant_client import QdrantClient
    try:
        client = QdrantClient(url=url, check_compatibility=False)
    except (TypeError, AssertionError):  # the option does not exist in old versions
        client = QdrantClient(url=url)
    client.delete_collection("a") if write else client.get_collections()


def run_meilisearch(url, write):
    import meilisearch
    client = meilisearch.Client(url, "x")
    client.create_index("a") if write else client.get_indexes()


def run_influxdb_client(url, write):
    from influxdb_client import InfluxDBClient
    from influxdb_client.client.write_api import SYNCHRONOUS
    client = InfluxDBClient(url=url, token="x", org="o")
    if write:
        client.write_api(write_options=SYNCHRONOUS).write("b", "o", "m f=1")
    else:
        client.buckets_api().find_buckets()


def run_huggingface_hub(url, write):
    os.environ.update(HF_ENDPOINT=url, HF_HUB_DISABLE_TELEMETRY="1", HF_HOME="/tmp/hf" + url.rsplit(":", 1)[1])
    if write:
        from huggingface_hub import HfApi
        HfApi(token="hf_x").create_repo("a/b")
    else:
        from huggingface_hub import hf_hub_download
        hf_hub_download("a/b", "c.txt")


def run_google_cloud_storage(url, write):
    os.environ["STORAGE_EMULATOR_HOST"] = url
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import storage
    client = storage.Client(project="p", credentials=AnonymousCredentials(), client_options={"api_endpoint": url})
    client.bucket("b").blob("o").upload_from_string("a") if write else client.get_bucket("b")


def run_azure_storage_blob(url, write):
    from azure.storage.blob import BlobServiceClient
    blob = BlobServiceClient(url + "/acc", credential="eA==").get_blob_client("c", "b")
    blob.upload_blob(b"a", overwrite=True) if write else blob.get_blob_properties()


def run_datadog(url, write):
    import datadog
    datadog.initialize(api_key="x", app_key="y", api_host=url, mute=False)
    datadog.api.Event.create(title="a", text="b") if write else datadog.api.Monitor.get_all()


def run_redis(url, write):
    import redis
    client = redis.Redis(port=int(url.rsplit(":", 1)[1]))
    client.incr("a") if write else client.get("a")


def run_notion_client(url, write):
    from notion_client import Client
    client = Client(auth="x", base_url=url)
    client.pages.create(parent={"page_id": "a"}, properties={}) if write else client.users.list()
