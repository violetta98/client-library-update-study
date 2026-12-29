"""The calls of adapters.py with a time limit of 5 seconds and 2 retries (or none, see RETRIES), set through the public options of each library.

Usage: python explicit.py LIBRARY URL read|write
Command line and output are the same as in adapters.py. Where a library has no option for the limit or for the
number of retries, that part is left out. See ../data/explicit_python_notes.csv.
"""
import asyncio
import os

import adapters
from adapters import first

LIMIT = 5
RETRIES = int(os.environ.get("RETRIES", 2))  # 0 in the second run
# These libraries limit retries by total time and not by number, but retry=None switches them off.
NO_GOOGLE_RETRIES = {} if RETRIES else {"retry": None}


def run_cohere(url, write):
    import cohere
    try:
        client = cohere.Client("x", base_url=url)
        options = {"request_options": {"timeout_in_seconds": LIMIT, "max_retries": RETRIES}}
    except TypeError:  # before 5.0
        client, options = cohere.Client("x", api_url=url, timeout=LIMIT, max_retries=RETRIES), {}
    client.chat(message="a", **options)


def run_e2b(url, write):
    os.environ.update(E2B_API_URL=url, E2B_API_KEY="e2b_" + "0" * 40)
    from e2b import Sandbox
    Sandbox.list(request_timeout=LIMIT).next_items()


def run_elasticsearch(url, write):
    import elasticsearch
    if elasticsearch.__version__[0] >= 8:
        client = elasticsearch.Elasticsearch(url, request_timeout=LIMIT, max_retries=RETRIES)
    else:
        client = elasticsearch.Elasticsearch([url], timeout=LIMIT, max_retries=RETRIES)
    client.get(index="a", id="1")


def run_gcsfs(url, write):
    os.environ["STORAGE_EMULATOR_HOST"] = url
    import gcsfs
    fs = gcsfs.GCSFileSystem(project="p", token="anon", endpoint_url=url, requests_timeout=LIMIT)
    fs.mkdir("bucket")


def run_google_cloud_bigquery(url, write):
    from google.cloud import bigquery
    client = bigquery.Client(project="p", credentials=adapters._google_credentials(),
                             client_options={"api_endpoint": url})
    client.create_dataset("d", timeout=LIMIT, **NO_GOOGLE_RETRIES)


def run_google_cloud_storage(url, write):
    os.environ["STORAGE_EMULATOR_HOST"] = url
    from google.cloud import storage
    client = storage.Client(project="p", credentials=adapters._google_credentials(),
                            client_options={"api_endpoint": url})
    client.get_bucket("b", timeout=LIMIT, **NO_GOOGLE_RETRIES)


def run_minio(url, write):
    import minio
    import urllib3
    # The documented way is an own urllib3 pool. Apart from the two numbers it is the pool that minio makes itself.
    pool = urllib3.PoolManager(
        timeout=urllib3.Timeout(connect=LIMIT, read=LIMIT), maxsize=10,
        retries=urllib3.Retry(total=RETRIES, backoff_factor=0.2, status_forcelist=[500, 502, 503, 504]))
    client = minio.Minio(url.replace("http://", ""), access_key="x", secret_key="y", secure=False,
                         region="us-east-1", http_client=pool)
    client.bucket_exists("bucket")


def run_mixpanel(url, write):
    import mixpanel
    consumer = first(
        lambda: mixpanel.Consumer(events_url=url + "/track", request_timeout=LIMIT, retry_limit=RETRIES),
        lambda: mixpanel.Consumer(events_url=url + "/track", request_timeout=LIMIT))  # before 4.7 without retries
    mixpanel.Mixpanel("x", consumer=consumer).track("u", "a")


def run_opentelemetry_exporter_otlp_proto_http(url, write):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExportResult

    result = []

    class Exporter(OTLPSpanExporter):
        def export(self, spans):
            result.append(super().export(spans))
            return result[-1]
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(Exporter(endpoint=url + "/v1/traces", timeout=LIMIT)))
    provider.get_tracer("t").start_span("a").end()
    if result != [SpanExportResult.SUCCESS]:
        raise RuntimeError("export failed")


def run_pinecone(url, write):
    import pinecone
    # In 9.0 max_retries is the number of all attempts, since 9.1 the number of retries.
    number = RETRIES + 1 if pinecone.__version__.startswith("9.0.") else RETRIES
    client = pinecone.Pinecone(api_key="x", host=url, timeout=LIMIT,
                               retry_config=pinecone.RetryConfig(max_retries=number))
    client.list_indexes()


def run_portkey_ai(url, write):
    from portkey_ai import Portkey
    client = Portkey(api_key="x", base_url=url, virtual_key="v")
    client.models.list(timeout=LIMIT)


def run_postgrest(url, write):
    from postgrest import SyncPostgrestClient
    SyncPostgrestClient(url, timeout=LIMIT).from_("t").insert({"a": 1}).execute()


def run_stripe(url, write):
    import stripe
    stripe.api_key, stripe.api_base = "x", url
    stripe.default_http_client = stripe.new_default_http_client(timeout=LIMIT)
    stripe.max_network_retries = RETRIES
    stripe.Customer.list()


def run_trino(url, write):
    import trino
    host, port = url.replace("http://", "").split(":")
    cursor = trino.dbapi.connect(host=host, port=int(port), user="u", request_timeout=LIMIT,
                                 max_attempts=RETRIES + 1).cursor()
    cursor.execute("SELECT 1")
    cursor.fetchall()


def run_web3(url, write):
    from web3 import Web3
    provider = Web3.HTTPProvider(url, request_kwargs={"timeout": LIMIT})
    if hasattr(provider, "exception_retry_configuration"):  # since 7.0; its "retries" are all attempts
        provider.exception_retry_configuration.retries = RETRIES + 1
    Web3(provider).eth.block_number


def run_aiohttp(url, write):
    import aiohttp

    async def main():
        limit = aiohttp.ClientTimeout(sock_connect=LIMIT, sock_read=LIMIT)
        async with aiohttp.ClientSession(timeout=limit) as session:
            async with session.get(url + "/item") as response:
                response.raise_for_status()
                await response.read()
    asyncio.run(main())


def run_atlassian_python_api(url, write):
    from atlassian import Jira
    # A separate switch, on by default, repeats every 429 with Retry-After and ignores max_backoff_retries.
    client = Jira(url=url, username="u", password="p", timeout=LIMIT, backoff_and_retry=RETRIES > 0,
                  max_backoff_retries=RETRIES, retry_with_header=False)
    client.issue("A-1")


def run_azure_cosmos(url, write):
    from azure.cosmos import CosmosClient
    client = CosmosClient(url, credential=adapters.AZURE_KEY, connection_verify=False,
                          connection_timeout=LIMIT, retry_total=RETRIES)
    list(client.list_databases(read_timeout=LIMIT))  # connection_timeout does not cover waiting for the answer


AZURE_STORAGE = {"connection_timeout": LIMIT, "read_timeout": LIMIT, "retry_total": RETRIES}


def run_azure_storage_blob(url, write):
    from azure.storage.blob import BlobServiceClient
    blob = BlobServiceClient(url + "/acc", credential="eA==", **AZURE_STORAGE).get_blob_client("c", "b")
    blob.upload_blob(b"a", overwrite=True)


def run_azure_storage_file_datalake(url, write):
    from azure.storage.filedatalake import DataLakeServiceClient
    client = DataLakeServiceClient(url, credential=adapters.azure_named_key(), **AZURE_STORAGE)
    list(client.list_file_systems())


def run_azure_storage_file_share(url, write):
    from azure.storage.fileshare import ShareClient
    ShareClient(url, "s", credential=adapters.azure_named_key(), **AZURE_STORAGE).get_share_properties()


def run_azure_storage_queue(url, write):
    from azure.storage.queue import QueueClient
    QueueClient(url + "/acc", "q", credential=adapters.AZURE_KEY, **AZURE_STORAGE).get_queue_properties()


def run_botocore(url, write):
    import botocore.session
    from botocore.config import Config
    client = botocore.session.get_session().create_client(
        "s3", region_name="us-east-1", endpoint_url=url, aws_access_key_id="x", aws_secret_access_key="y",
        config=Config(connect_timeout=LIMIT, read_timeout=LIMIT, retries={"total_max_attempts": RETRIES + 1}))
    client.put_object(Bucket="bucket", Key="key", Body=b"a")


def run_databricks_sdk(url, write):
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.core import Config
    WorkspaceClient(config=Config(host=url, token="x", http_timeout_seconds=LIMIT)).clusters.start("c")


# discord-py, google-generativeai and gradio-client have no option for either part: main() uses the default call.


def run_elevenlabs(url, write):
    from elevenlabs.client import ElevenLabs
    ElevenLabs(api_key="x", base_url=url, timeout=LIMIT).models.list(request_options={"max_retries": RETRIES})


def run_exa_py(url, write):
    from exa_py import Exa
    first(lambda: Exa("x", base_url=url, timeout=LIMIT), lambda: Exa("x", base_url=url)).search("a")


def run_gcloud_aio_auth(url, write):
    import aiohttp
    from gcloud.aio.auth import AioSession

    async def main():
        session = AioSession(None)
        limit = aiohttp.ClientTimeout(sock_connect=LIMIT, sock_read=LIMIT)
        await session.get(url + "/item", headers={}, params={}, timeout=limit)
        await session.close()
    asyncio.run(main())


def run_huggingface_hub(url, write):
    os.environ.update(HF_ENDPOINT=url, HF_HUB_DISABLE_TELEMETRY="1", HF_HOME="/tmp/hf" + url.rsplit(":", 1)[1],
                      HF_HUB_ETAG_TIMEOUT=str(LIMIT), HF_HUB_DOWNLOAD_TIMEOUT=str(LIMIT))
    from huggingface_hub import hf_hub_download
    hf_hub_download("a/b", "c.txt")


def run_influxdb_client(url, write):
    from influxdb_client import InfluxDBClient
    from influxdb_client.client.write_api import SYNCHRONOUS
    from urllib3 import Retry
    retries = Retry(total=RETRIES, backoff_factor=0.2, status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["POST"])
    client = InfluxDBClient(url=url, token="x", org="o", timeout=LIMIT * 1000, retries=retries)
    client.write_api(write_options=SYNCHRONOUS).write("b", "o", "m f=1")


def run_jira(url, write):
    from jira import JIRA
    client = JIRA(server=url, basic_auth=("u", "p"), get_server_info=False, timeout=LIMIT, max_retries=RETRIES)
    client.issue("A-1")


def run_kubernetes_asyncio(url, write):
    from kubernetes_asyncio import client

    async def main():
        configuration = client.Configuration()
        configuration.host = url
        async with client.ApiClient(configuration) as api_client:
            await client.CoreV1Api(api_client).create_namespace(
                client.V1Namespace(metadata=client.V1ObjectMeta(name="a")), _request_timeout=LIMIT)
    asyncio.run(main())


def run_langsmith(url, write):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    from langsmith import Client
    from urllib3 import Retry
    # Apart from the number it is the Retry that langsmith makes itself.
    retries = Retry(total=RETRIES, status_forcelist=[502, 503, 504, 408, 425], backoff_factor=0.5,
                    raise_on_redirect=False, raise_on_status=False, allowed_methods=None)
    list(Client(api_url=url, api_key="x", timeout_ms=LIMIT * 1000, retry_config=retries).list_datasets())


def run_launchdarkly_server_sdk(url, write):
    import ldclient
    from ldclient.config import Config, HTTPConfig
    config = Config("sdk-x", base_uri=url, stream=False, send_events=False,
                    http=HTTPConfig(connect_timeout=LIMIT, read_timeout=LIMIT))
    client = ldclient.LDClient(config, start_wait=600)
    if not client.is_initialized():
        raise RuntimeError("not initialized")


def run_livekit_api(url, write):
    import aiohttp
    from livekit import api

    async def main():
        # failover is a switch for three attempts and only works with hosts of LiveKit Cloud.
        client = api.LiveKitAPI(url, "key", "s" * 32, timeout=aiohttp.ClientTimeout(total=LIMIT),
                                failover=RETRIES > 0)
        try:
            await client.room.list_rooms(api.ListRoomsRequest())
        finally:
            await client.aclose()
    asyncio.run(main())


def run_microsoft_kiota_http(url, write):
    import httpx
    from kiota_http.kiota_client_factory import KiotaClientFactory
    from kiota_http.middleware.options import RetryHandlerOption

    async def main():
        client = KiotaClientFactory.create_with_default_middleware(
            client=httpx.AsyncClient(timeout=httpx.Timeout(LIMIT), http2=True),
            options={RetryHandlerOption.get_key(): RetryHandlerOption(max_retries=RETRIES)})
        (await client.post(url + "/item", json={})).raise_for_status()
    asyncio.run(main())


def run_mistralai(url, write):
    from mistralai.client import Mistral
    from pilot_adapters import CHAT
    # Retries are limited by total time and not by number, and are off by default. None switches them off explicitly.
    options = {} if RETRIES else {"retry_config": None}
    Mistral(api_key="x", server_url=url, timeout_ms=LIMIT * 1000, **options).chat.complete(**CHAT)


def run_mlflow_skinny(url, write):
    os.environ.update(MLFLOW_HTTP_REQUEST_TIMEOUT=str(LIMIT), MLFLOW_HTTP_REQUEST_MAX_RETRIES=str(RETRIES))
    from mlflow.tracking import MlflowClient
    MlflowClient(tracking_uri=url).create_experiment("a")


def run_msgraph_core(url, write):
    from collections import namedtuple

    from msgraph.core import GraphClient

    class Token:
        def get_token(self, *scopes, **kwargs):
            return namedtuple("T", "token expires_on")("t", 9999999999)
    client = GraphClient(credential=Token(), timeout=(LIMIT, LIMIT), max_retries=RETRIES)
    client.post(url + "/item", json={}).raise_for_status()


def run_office365_rest_python_client(url, write):
    from office365.runtime.auth.token_response import TokenResponse
    from office365.sharepoint.client_context import ClientContext
    client = ClientContext(url).with_access_token(lambda: TokenResponse(access_token="x", token_type="Bearer"))
    client.pending_request().with_transport(timeout=LIMIT)
    if RETRIES:  # off by default; max_retry is the number of all attempts
        client.with_auto_retry(max_retry=RETRIES + 1)
    client.load(client.web).execute_query()


def run_posthog(url, write):
    from posthog import Posthog
    errors = []
    client = Posthog("x", host=url, sync_mode=True, on_error=lambda e, items: errors.append(e),
                     timeout=LIMIT, max_retries=RETRIES)
    client.capture(distinct_id="u", event="a")
    if errors:
        raise errors[0]


def run_pygithub(url, write):
    from github import Github
    Github("x", base_url=url, timeout=LIMIT, retry=RETRIES or None).get_user("a")


def run_redis(url, write):
    import redis
    from redis.backoff import ExponentialBackoff
    from redis.retry import Retry
    # Before 6.0 the Retry object works for commands only together with retry_on_error.
    errors = [redis.exceptions.ConnectionError, redis.exceptions.TimeoutError] if RETRIES else []
    client = redis.Redis(port=int(url.rsplit(":", 1)[1]), socket_timeout=LIMIT, socket_connect_timeout=LIMIT,
                         retry=Retry(ExponentialBackoff(), RETRIES), retry_on_error=errors)
    client.incr("a")


def run_reductoai(url, write):
    from reducto import Reducto
    client = Reducto(api_key="x", base_url=url, timeout=LIMIT, max_retries=RETRIES)
    first(lambda: client.parse.run(input="http://example.com/a.pdf"),
          lambda: client.parse.run(document_url="http://example.com/a.pdf"))


def run_storage3(url, write):
    from storage3 import create_client
    first(lambda: create_client(url, {"apiKey": "x"}, is_async=False, timeout=LIMIT),
          lambda: create_client(url, {"apiKey": "x"}, is_async=False)).list_buckets()  # before 0.5.1


def run_supabase_functions(url, write):
    from supabase_functions import SyncFunctionsClient  # create_client does not pass a limit on
    SyncFunctionsClient(url, {}, timeout=LIMIT, verify=True).invoke("f", {"body": {"a": 1}})


def run_svix(url, write):
    from svix.api import ApplicationIn, Svix, SvixOptions
    client = Svix("x", SvixOptions(server_url=url, timeout=LIMIT, retry_schedule=[0.05, 0.1][:RETRIES]))
    client.application.create(ApplicationIn(name="a"))


def run_workos(url, write):
    from workos import WorkOSClient
    options = dict(api_key="x", client_id="c", base_url=url + "/", request_timeout=LIMIT)
    client = first(lambda: WorkOSClient(max_retries=RETRIES, **options),
                   lambda: WorkOSClient(**options))  # before 6.0 without retries
    client.organizations.create_organization(name="a")


if __name__ == "__main__":
    # main() looks for the functions in adapters.py, so the ones above take the place of those with default settings.
    vars(adapters).update({name: value for name, value in list(globals().items()) if name.startswith("run_")})
    adapters.main()
