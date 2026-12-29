"""One read and one write per library, using its public API and default settings.

Usage: python adapters.py LIBRARY URL read|write
Prints one JSON line with the outcome and the duration of the call.
OPERATIONS tells the server which requests belong to the measured operation.
"""
import asyncio
import json
import os
import sys
import time

GET, POST, PUT = "GET", "POST", "PUT"
# library: (read method, read path, write method, write path)
OPERATIONS = {
    # HTTP clients
    "httplib2": (GET, "/item", POST, "/item"),
    "tornado": (GET, "/item", POST, "/item"),
    "pycurl": (GET, "/item", POST, "/item"),
    "gcloud-aio-auth": (GET, "/item", POST, "/item"),
    "azure-core": (GET, "/item", POST, "/item"),
    "msgraph-core": (GET, "/item", POST, "/item"),
    # AI services
    "google-genai": (GET, "/models", POST, ":generateContent"),
    "google-generativeai": (GET, "/models", POST, ":generateContent"),
    "ollama": (GET, "/api/tags", POST, "/api/generate"),
    "elevenlabs": (GET, "/v1/models", POST, "/v1/text-to-speech"),
    "voyageai": (None, None, POST, "/embeddings"),
    "exa-py": (None, None, POST, "/search"),
    "firecrawl-py": (None, None, POST, "/scrape"),
    "tavily-python": (None, None, POST, "/search"),
    "turbopuffer": (GET, "/namespaces", POST, "/namespaces/"),
    "portkey-ai": (GET, "/models", POST, "/chat/completions"),
    "langsmith": (GET, "/sessions|/datasets", POST, "/datasets"),
    "langgraph-sdk": (GET, "/threads/", POST, "/threads"),
    "reductoai": (GET, "/version|/jobs", POST, "/parse"),
    "e2b": (GET, "/sandboxes", POST, "/sandboxes"),
    "gradio-client": (GET, "/config", None, None),
    "tritonclient": (GET, "/v2/models|/metadata", POST, "/infer"),
    "pinecone": (GET, "/indexes", POST, "/indexes"),
    # SaaS
    "twilio": (GET, "/Messages", POST, "/Messages"),
    "sendgrid": (GET, "/api_keys", POST, "/mail/send"),
    "atlassian-python-api": (GET, "/issue/", POST, "/issue"),
    "jira": (GET, "/issue/", POST, "/issue"),
    "discord-py": (GET, "/users/", POST, "/messages"),
    "simple-salesforce": (GET, "/query", POST, "/sobjects/"),
    "resend": (GET, "/domains", POST, "/emails"),
    "line-bot-sdk": (GET, "/profile", POST, "/message/push"),
    "workos": (GET, "/organizations", POST, "/organizations"),
    "svix": (GET, "/app", POST, "/app"),
    "hubspot-api-client": (GET, "/contacts", POST, "/contacts"),
    "python-telegram-bot": ("GET|POST", "/getMe", POST, "/sendMessage"),
    "looker-sdk": (GET, "/user", POST, "/looks|/queries"),
    "oci": (GET, "/n", PUT, "/n/ns/b/"),
    "livekit-api": (POST, "/ListRooms", POST, "/CreateRoom"),
    "google-api-python-client": (GET, "/items", POST, "/items"),
    "office365-rest-python-client": (GET, "(?i)/web", None, None),
    # Cloud and storage
    "google-cloud-bigquery": (GET, "/datasets", POST, "/datasets"),
    "google-cloud-translate": (GET, "/languages", POST, "/v2"),
    "azure-cosmos": (GET, "/dbs", POST, "/dbs"),
    "azure-storage-queue": (GET, "/q", POST, "/q/messages"),
    "azure-storage-file-share": (GET, "/s", PUT, "/s"),
    "azure-storage-file-datalake": (GET, "/", PUT, "/fs"),
    "azure-data-tables": (GET, "/Tables", POST, "/Tables"),
    "azure-appconfiguration": (GET, "/kv", PUT, "/kv"),
    "minio": ("GET|HEAD", "^/bucket", PUT, "^/bucket/o"),
    "databricks-sdk": (GET, "/clusters/list", POST, "/clusters/"),
    "kubernetes-asyncio": (GET, "/namespaces", POST, "/namespaces"),
    "gcsfs": (GET, "/b/", POST, "/b"),
    "postgrest": (GET, "/t", POST, "/t"),
    "storage3": (GET, "/bucket", POST, "/bucket"),
    "supabase-auth": (GET, "/user", POST, "/token|/signup"),
    "supabase-functions": (None, None, POST, "/f"),
    # Data services
    "trino": (None, None, POST, "/v1/statement"),
    "web3": (POST, "/", None, None),
    "chromadb": (GET, "/collections", POST, "/collections"),
    "pyiceberg": (GET, "/namespaces", POST, "/namespaces"),
    # Observability
    "sentry-sdk": (None, None, POST, "/envelope|/store"),
    "opentelemetry-exporter-otlp-proto-http": (None, None, POST, "/v1/traces"),
    "posthog": (POST, "/decide|/flags", POST, "/batch|/capture|/events"),
    "mixpanel": (None, None, POST, "/track"),
    "datadog-api-client": (GET, "/monitor", POST, "/events"),
    "snowplow-tracker": (GET, "/i", POST, "/tp2"),
    "opencensus-ext-azure": (None, None, POST, "/track"),
    "mlflow-skinny": ("GET|POST", "/experiments/", POST, "/experiments/create"),
    # Tools
    "selenium": (GET, "/url", POST, "/url"),
    "pooch": (GET, "/item", None, None),
    "microsoft-kiota-http": (GET, "/item", POST, "/item"),
    "launchdarkly-server-sdk": (GET, "/sdk/", None, None),
}

def first(*calls):
    """Return the first variant that the installed version supports."""
    for call in calls[:-1]:
        try:
            return call()
        except (ImportError, AttributeError, TypeError):
            pass
    return calls[-1]()


def run_httplib2(url, write):
    import httplib2
    http = httplib2.Http()
    http.request(url + "/item", "POST" if write else "GET", body=b"a=1" if write else None)


def run_tornado(url, write):
    from tornado.httpclient import HTTPClient
    if write:
        HTTPClient().fetch(url + "/item", method="POST", body=b"a=1")
    else:
        HTTPClient().fetch(url + "/item")


def run_pycurl(url, write):
    import pycurl
    curl = pycurl.Curl()
    curl.setopt(curl.URL, url + "/item")
    curl.setopt(curl.WRITEFUNCTION, lambda data: None)
    curl.setopt(curl.FAILONERROR, True)
    if write:
        curl.setopt(curl.POSTFIELDS, "a=1")
    curl.perform()


def run_gcloud_aio_auth(url, write):
    from gcloud.aio.auth import AioSession

    async def main():
        session = AioSession(None)
        if write:
            await session.post(url + "/item", headers={}, data="{}", params={})
        else:
            await session.get(url + "/item", headers={}, params={})
        await session.close()
    asyncio.run(main())


def run_azure_core(url, write):
    from azure.core import PipelineClient
    client = PipelineClient(url)
    request = client.post("/item", content={"a": 1}) if write else client.get("/item")
    response = client._pipeline.run(request).http_response
    if response.status_code >= 400:
        raise RuntimeError(f"HTTP {response.status_code}")


def run_msgraph_core(url, write):
    first(lambda: _graph_old(url, write), lambda: _graph_new(url, write))


def _graph_old(url, write):
    from msgraph.core import GraphClient

    class Token:
        def get_token(self, *scopes, **kwargs):
            from collections import namedtuple
            return namedtuple("T", "token expires_on")("t", 9999999999)
    client = GraphClient(credential=Token())
    response = client.post(url + "/item", json={}) if write else client.get(url + "/item")
    response.raise_for_status()


def _graph_new(url, write):
    from msgraph_core import GraphClientFactory

    async def main():
        client = GraphClientFactory.create_with_default_middleware()
        call = client.post(url + "/item", json={}) if write else client.get(url + "/item")
        (await call).raise_for_status()
    asyncio.run(main())


def run_microsoft_kiota_http(url, write):
    from kiota_http.kiota_client_factory import KiotaClientFactory

    async def main():
        client = first(lambda: KiotaClientFactory.create_with_default_middleware(),
                       lambda: KiotaClientFactory().create_with_default_middleware())
        call = client.post(url + "/item", json={}) if write else client.get(url + "/item")
        (await call).raise_for_status()
    asyncio.run(main())


def run_google_genai(url, write):
    from google import genai
    client = genai.Client(api_key="x", http_options={"base_url": url})
    if write:
        client.models.generate_content(model="m", contents="a")
    else:
        list(client.models.list())


def run_google_generativeai(url, write):
    import google.generativeai as genai
    genai.configure(api_key="x", transport="rest", client_options={"api_endpoint": url})
    if write:
        genai.GenerativeModel("m").generate_content("a")
    else:
        list(genai.list_models())


def run_ollama(url, write):
    import ollama
    client = ollama.Client(host=url)
    client.generate(model="m", prompt="a") if write else client.list()


def run_elevenlabs(url, write):
    from elevenlabs.client import ElevenLabs
    client = ElevenLabs(api_key="x", base_url=url)
    if not write:
        return first(lambda: client.models.list(), lambda: client.models.get_all())
    audio = first(lambda: client.text_to_speech.convert(voice_id="v", text="a", model_id="m"),
                  lambda: client.text_to_speech.convert("v", text="a"))
    b"".join(audio)


def run_voyageai(url, write):
    import voyageai
    voyageai.api_base = url
    client = first(lambda: voyageai.Client(api_key="x", base_url=url),
                   lambda: voyageai.Client(api_key="x"))
    client.embed(["a"], model="voyage-2")


def run_exa_py(url, write):
    from exa_py import Exa
    Exa("x", base_url=url).search("a")


def run_firecrawl_py(url, write):
    first(lambda: _firecrawl_new(url), lambda: _firecrawl_old(url))


def _firecrawl_new(url):
    from firecrawl import Firecrawl
    Firecrawl(api_key="fc-x", api_url=url).scrape("http://example.com")


def _firecrawl_old(url):
    from firecrawl import FirecrawlApp
    FirecrawlApp(api_key="fc-x", api_url=url).scrape_url("http://example.com")


def run_tavily_python(url, write):
    from tavily import TavilyClient
    client = first(lambda: TavilyClient(api_key="tvly-x", api_base_url=url),
                   lambda: TavilyClient(api_key="tvly-x"))
    client.base_url = url
    client.search("a")


def run_turbopuffer(url, write):
    import turbopuffer
    client = turbopuffer.Turbopuffer(api_key="x", base_url=url)
    if write:
        client.namespace("n").write(upsert_rows=[{"id": 1, "vector": [0.1]}],
                                    distance_metric="cosine_distance")
    else:
        list(client.namespaces())


def run_portkey_ai(url, write):
    from portkey_ai import Portkey
    client = Portkey(api_key="x", base_url=url, virtual_key="v")
    if write:
        client.chat.completions.create(model="m", messages=[{"role": "user", "content": "a"}])
    else:
        client.models.list()


def run_langsmith(url, write):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    from langsmith import Client
    client = Client(api_url=url, api_key="x")
    if write:
        client.create_dataset("a")
    else:
        list(client.list_datasets())


def run_langgraph_sdk(url, write):
    from langgraph_sdk import get_client

    async def main():
        client = get_client(url=url)
        await (client.threads.create() if write else client.threads.get("t"))
    asyncio.run(main())


def run_reductoai(url, write):
    from reducto import Reducto
    client = Reducto(api_key="x", base_url=url)
    if not write:
        return first(lambda: client.api_version(), lambda: client.job.get("j"))
    first(lambda: client.parse.run(input="http://example.com/a.pdf"),
          lambda: client.parse.run(document_url="http://example.com/a.pdf"))


def run_gradio_client(url, write):
    from gradio_client import Client
    Client(url, verbose=False)


def run_tritonclient(url, write):
    import numpy
    from tritonclient.http import InferenceServerClient, InferInput
    client = InferenceServerClient(url.replace("http://", ""))
    if write:
        value = InferInput("a", [1], "FP32")
        value.set_data_from_numpy(numpy.array([1.0], dtype=numpy.float32))
        client.infer("m", [value])
    else:
        client.get_model_metadata("m")


def run_pinecone(url, write):
    from pinecone import Pinecone, ServerlessSpec
    client = Pinecone(api_key="x", host=url)
    if write:
        client.create_index("a", dimension=2, metric="cosine", timeout=-1,
                            spec=ServerlessSpec(cloud="aws", region="us-east-1"))
    else:
        client.list_indexes()


def run_twilio(url, write):
    from twilio.rest import Client
    client = Client("AC0", "x")
    api = client.api
    api.base_url = url
    account = first(lambda: api.v2010.account, lambda: api.account)
    if write:
        account.messages.create(to="+15005550006", from_="+15005550006", body="a")
    else:
        account.messages.list(limit=1)


def run_sendgrid(url, write):
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail
    client = first(lambda: SendGridAPIClient("x", host=url), lambda: SendGridAPIClient(api_key="x", host=url))
    if write:
        client.send(Mail("a@example.com", "b@example.com", "s", "<p>t</p>"))
    else:
        client.client.api_keys.get()


def run_atlassian_python_api(url, write):
    from atlassian import Jira
    client = Jira(url=url, username="u", password="p")
    if write:
        client.issue_create({"summary": "a"})
    else:
        client.issue("A-1")


def run_jira(url, write):
    from jira import JIRA
    client = JIRA(server=url, basic_auth=("u", "p"), get_server_info=False)
    if write:
        client.create_issue(fields={"summary": "a", "project": {"key": "A"}, "issuetype": {"name": "Bug"}},
                            prefetch=False)
    else:
        client.issue("A-1")


def run_discord_py(url, write):
    import discord
    from discord.http import HTTPClient, Route
    Route.BASE = url

    async def main():
        http = first(lambda: HTTPClient(asyncio.get_running_loop()), lambda: HTTPClient())
        await http.static_login("x" * 24 + ".y.z")
        if write:
            await http.request(Route("POST", "/channels/{channel_id}/messages", channel_id=1),
                               json={"content": "a"})
    asyncio.run(main())


def run_simple_salesforce(url, write):
    from simple_salesforce import Salesforce
    client = Salesforce(session_id="x", instance_url=url)
    client.base_url = url + "/services/data/v59.0/"
    if write:
        contact = client.Contact
        contact.base_url = url + "/services/data/v59.0/sobjects/Contact/"
        contact.create({"LastName": "a"})
    else:
        client.query("SELECT Id FROM Contact")


def run_resend(url, write):
    import resend
    resend.api_key = "x"
    resend.api_url = url
    if write:
        resend.Emails.send({"from": "a@example.com", "to": "b@example.com", "subject": "s", "html": "t"})
    else:
        resend.Domains.list()


def run_line_bot_sdk(url, write):
    from linebot import LineBotApi
    from linebot.models import TextSendMessage
    client = LineBotApi("x", endpoint=url)
    if write:
        client.push_message("u", TextSendMessage(text="a"))
    else:
        client.get_profile("u")


def run_workos(url, write):
    first(lambda: _workos_new(url, write), lambda: _workos_old(url, write))


def _workos_new(url, write):
    from workos import WorkOSClient
    client = WorkOSClient(api_key="x", client_id="c", base_url=url + "/")
    client.organizations.create_organization(name="a") if write else client.organizations.list_organizations()


def _workos_old(url, write):
    import workos
    workos.api_key, workos.client_id, workos.base_api_url = "x", "c", url + "/"
    from workos import client
    client.organizations.create_organization({"name": "a"}) if write else client.organizations.list_organizations()


def run_svix(url, write):
    from svix.api import ApplicationIn, Svix, SvixOptions
    client = Svix("x", SvixOptions(server_url=url))
    client.application.create(ApplicationIn(name="a")) if write else client.application.list()


def run_hubspot_api_client(url, write):
    from hubspot import HubSpot
    client = first(lambda: HubSpot(access_token="x"), lambda: HubSpot(api_key="x"))
    api = client.crm.contacts.basic_api
    api.api_client.configuration.host = url
    if not write:
        return api.get_page()
    from hubspot.crm.contacts import SimplePublicObjectInput
    body = SimplePublicObjectInput(properties={"email": "a@example.com"})
    first(lambda: api.create(simple_public_object_input_for_create={"properties": {"email": "a"}}),
          lambda: api.create(simple_public_object_input=body))


def run_python_telegram_bot(url, write):
    import inspect
    from telegram import Bot
    bot = Bot("123:x", base_url=url + "/bot")

    async def call(function, *args):
        result = function(*args)
        if inspect.isawaitable(result):
            await result

    async def main():
        if write:
            if inspect.iscoroutinefunction(bot.initialize) if hasattr(bot, "initialize") else False:
                await bot._request[1].initialize()
            await call(bot.send_message, 1, "a")
        else:
            await call(bot.get_me)
    asyncio.run(main())


def run_looker_sdk(url, write):
    os.environ.update(LOOKERSDK_BASE_URL=url, LOOKERSDK_CLIENT_ID="x", LOOKERSDK_CLIENT_SECRET="y",
                      LOOKERSDK_VERIFY_SSL="false")
    import looker_sdk
    client = first(lambda: looker_sdk.init40(), lambda: looker_sdk.init31())
    if write:
        client.create_query(body={"model": "m", "view": "v"})
    else:
        client.me()


def run_oci(url, write):
    import oci
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(65537, 2048).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()).decode()
    config = {"user": "ocid1.user.oc1..a", "tenancy": "ocid1.tenancy.oc1..a",
              "fingerprint": ":".join(["aa"] * 16), "key_content": key, "region": "us-ashburn-1"}
    client = oci.object_storage.ObjectStorageClient(config, service_endpoint=url)
    client.put_object("ns", "b", "o", b"a") if write else client.get_namespace()


def run_livekit_api(url, write):
    from livekit import api

    async def main():
        client = api.LiveKitAPI(url, "key", "s" * 32)
        try:
            if write:
                await client.room.create_room(api.CreateRoomRequest(name="a"))
            else:
                await client.room.list_rooms(api.ListRoomsRequest())
        finally:
            await client.aclose()
    asyncio.run(main())


def run_google_api_python_client(url, write):
    from googleapiclient.discovery import build_from_document
    method = {"id": "x.items.list", "path": "items", "httpMethod": "GET", "parameters": {},
              "response": {"$ref": "Item"}}
    insert = dict(method, id="x.items.insert", httpMethod="POST", request={"$ref": "Item"})
    document = {
        "kind": "discovery#restDescription", "name": "x", "version": "v1", "rootUrl": url + "/",
        "servicePath": "", "baseUrl": url + "/", "batchPath": "batch", "parameters": {},
        "schemas": {"Item": {"id": "Item", "type": "object", "properties": {}}},
        "resources": {"items": {"methods": {"list": method, "insert": insert}}}}
    import httplib2
    service = build_from_document(document, http=httplib2.Http())
    request = service.items().insert(body={}) if write else service.items().list()
    request.execute()


def _google_credentials():
    from google.auth.credentials import AnonymousCredentials
    return AnonymousCredentials()


def run_google_cloud_bigquery(url, write):
    from google.cloud import bigquery
    client = bigquery.Client(project="p", credentials=_google_credentials(),
                             client_options={"api_endpoint": url})
    client.create_dataset("d") if write else list(client.list_datasets())


def run_google_cloud_translate(url, write):
    from google.cloud import translate_v2
    client = translate_v2.Client(credentials=_google_credentials(), client_options={"api_endpoint": url})
    client.translate("a", target_language="de") if write else client.get_languages()


AZURE_KEY = "a2V5a2V5a2V5a2V5"


def azure_named_key():
    return {"account_name": "acc", "account_key": AZURE_KEY}


def run_azure_cosmos(url, write):
    from azure.cosmos import CosmosClient
    client = CosmosClient(url, credential=AZURE_KEY, connection_verify=False)
    client.create_database("a") if write else list(client.list_databases())


def run_azure_storage_queue(url, write):
    from azure.storage.queue import QueueClient
    client = QueueClient(url + "/acc", "q", credential=AZURE_KEY)
    client.send_message("a") if write else client.get_queue_properties()


def run_azure_storage_file_share(url, write):
    from azure.storage.fileshare import ShareClient
    client = ShareClient(url, "s", credential=azure_named_key())
    client.create_share() if write else client.get_share_properties()


def run_azure_storage_file_datalake(url, write):
    from azure.storage.filedatalake import DataLakeServiceClient
    client = DataLakeServiceClient(url, credential=azure_named_key())
    client.create_file_system("fs") if write else list(client.list_file_systems())


def run_azure_data_tables(url, write):
    from azure.core.credentials import AzureNamedKeyCredential
    from azure.data.tables import TableServiceClient
    client = TableServiceClient(url, credential=AzureNamedKeyCredential("acc", AZURE_KEY))
    client.create_table("abc") if write else list(client.list_tables())


def run_azure_appconfiguration(url, write):
    from azure.appconfiguration import AzureAppConfigurationClient, ConfigurationSetting
    client = AzureAppConfigurationClient.from_connection_string(
        f"Endpoint={url};Id=x;Secret={AZURE_KEY}")
    if write:
        client.set_configuration_setting(ConfigurationSetting(key="a", value="b"))
    else:
        client.get_configuration_setting(key="a")


def run_minio(url, write):
    import io
    import minio
    host = url.replace("http://", "")
    client = first(lambda: minio.Minio(endpoint=host, access_key="x", secret_key="y", secure=False, region="us-east-1"),
                   lambda: minio.Minio(host, access_key="x", secret_key="y", secure=False, region="us-east-1"))
    if write:
        first(lambda: client.put_object(bucket_name="bucket", object_name="o", data=io.BytesIO(b"a"), length=1),
              lambda: client.put_object("bucket", "o", io.BytesIO(b"a"), 1))
    else:
        first(lambda: client.bucket_exists(bucket_name="bucket"), lambda: client.bucket_exists("bucket"))


def run_databricks_sdk(url, write):
    from databricks.sdk import WorkspaceClient
    client = WorkspaceClient(host=url, token="x")
    client.clusters.start("c") if write else list(client.clusters.list())


def run_kubernetes_asyncio(url, write):
    from kubernetes_asyncio import client

    async def main():
        configuration = client.Configuration()
        configuration.host = url
        async with client.ApiClient(configuration) as api_client:
            api = client.CoreV1Api(api_client)
            if write:
                await api.create_namespace(client.V1Namespace(metadata=client.V1ObjectMeta(name="a")))
            else:
                await api.list_namespace()
    asyncio.run(main())


def run_gcsfs(url, write):
    os.environ["STORAGE_EMULATOR_HOST"] = url
    import gcsfs
    fs = gcsfs.GCSFileSystem(project="p", token="anon", endpoint_url=url)
    fs.mkdir("bucket") if write else fs.info("b/o")


def run_postgrest(url, write):
    from postgrest import SyncPostgrestClient
    table = SyncPostgrestClient(url).from_("t")
    (table.insert({"a": 1}) if write else table.select("*")).execute()


def run_storage3(url, write):
    from storage3 import create_client
    client = create_client(url, {"apiKey": "x"}, is_async=False)
    client.create_bucket("a") if write else client.list_buckets()


def run_supabase_auth(url, write):
    from supabase_auth import SyncGoTrueClient
    client = SyncGoTrueClient(url=url)
    if write:
        client.sign_up({"email": "a@example.com", "password": "secret12"})
    else:
        client.get_user("eyJhbGciOiJIUzI1NiJ9.eyJyb2xlIjoiYW5vbiJ9.c2ln")


def run_supabase_functions(url, write):
    from supabase_functions import create_client
    first(lambda: create_client(url, {}, is_async=False, verify=True),
          lambda: create_client(url, {}, is_async=False)).invoke("f", {"body": {"a": 1}})


def run_trino(url, write):
    import trino
    host, port = url.replace("http://", "").split(":")
    cursor = trino.dbapi.connect(host=host, port=int(port), user="u").cursor()
    cursor.execute("SELECT 1")
    cursor.fetchall()


def run_web3(url, write):
    from web3 import Web3
    web3 = Web3(Web3.HTTPProvider(url))
    first(lambda: web3.eth.block_number, lambda: web3.eth.blockNumber)


def run_chromadb(url, write):
    import chromadb
    host, port = url.replace("http://", "").split(":")
    client = chromadb.HttpClient(host=host, port=int(port))
    client.create_collection("abc", embedding_function=None) if write else client.list_collections()


def run_pyiceberg(url, write):
    from pyiceberg.catalog.rest import RestCatalog
    catalog = RestCatalog("c", uri=url, token="x")
    catalog.create_namespace("a") if write else catalog.list_namespaces()


def run_sentry_sdk(url, write):
    import sentry_sdk
    sentry_sdk.init(url.replace("http://", "http://key@") + "/1", default_integrations=False)
    sentry_sdk.capture_message("a")
    sentry_sdk.flush(timeout=600)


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
    provider.add_span_processor(SimpleSpanProcessor(Exporter(endpoint=url + "/v1/traces")))
    provider.get_tracer("t").start_span("a").end()
    if result != [SpanExportResult.SUCCESS]:
        raise RuntimeError("export failed")


def run_posthog(url, write):
    from posthog import Posthog
    errors = []
    client = Posthog("x", host=url, sync_mode=True, on_error=lambda e, items: errors.append(e))
    if write:
        first(lambda: client.capture(distinct_id="u", event="a"), lambda: client.capture("u", "a"))
    else:
        client.get_all_flags("u")
    if errors:
        raise errors[0]


def run_mixpanel(url, write):
    import mixpanel
    consumer = mixpanel.Consumer(events_url=url + "/track")
    mixpanel.Mixpanel("x", consumer=consumer).track("u", "a")


def run_datadog_api_client(url, write):
    from datadog_api_client import ApiClient, Configuration
    configuration = Configuration(host=url, api_key={"apiKeyAuth": "x", "appKeyAuth": "y"})
    with ApiClient(configuration) as client:
        if write:
            from datadog_api_client.v1.api.events_api import EventsApi
            from datadog_api_client.v1.model.event_create_request import EventCreateRequest
            EventsApi(client).create_event(body=EventCreateRequest(title="a", text="b"))
        else:
            from datadog_api_client.v1.api.monitors_api import MonitorsApi
            MonitorsApi(client).list_monitors()


def run_snowplow_tracker(url, write):
    from snowplow_tracker import Emitter, StructuredEvent, Tracker
    host, port = url.replace("http://", "").split(":")
    failures = []
    options = dict(protocol="http", port=int(port), method="post" if write else "get",
                   on_failure=lambda count, events: failures.append(count))
    emitter = first(lambda: Emitter(host, batch_size=1, **options), lambda: Emitter(host, buffer_size=1, **options))
    tracker = first(lambda: Tracker("ns", emitter), lambda: Tracker(emitter))
    first(lambda: tracker.track(StructuredEvent("a", "b")), lambda: tracker.track_struct_event("a", "b"))
    if failures:
        raise RuntimeError("send failed")


def run_opencensus_ext_azure(url, write):
    from opencensus.ext.azure.common import Options
    from opencensus.ext.azure.trace_exporter import AzureExporter
    from opencensus.trace.samplers import AlwaysOnSampler
    from opencensus.trace.tracer import Tracer
    exporter = AzureExporter(connection_string="InstrumentationKey=" + "1" * 8 + "-1111-1111-1111-" + "1" * 12
                             + ";IngestionEndpoint=" + url, enable_stats_metrics=False)
    with Tracer(exporter=exporter, sampler=AlwaysOnSampler()).span(name="a"):
        pass
    first(lambda: exporter._worker.stop(600), lambda: exporter.exporter_thread.close(600))


def run_mlflow_skinny(url, write):
    from mlflow.tracking import MlflowClient
    client = MlflowClient(tracking_uri=url)
    client.create_experiment("a") if write else client.get_experiment("1")


def run_selenium(url, write):
    from selenium.webdriver.remote.remote_connection import RemoteConnection
    connection = RemoteConnection(url)
    if write:
        connection.execute("get", {"sessionId": "s", "url": "http://example.com"})
    else:
        connection.execute("getCurrentUrl", {"sessionId": "s"})


def run_pooch(url, write):
    import tempfile
    import pooch
    pooch.retrieve(url + "/item", known_hash=None, path=tempfile.mkdtemp(), progressbar=False)


def run_launchdarkly_server_sdk(url, write):
    import ldclient
    from ldclient.config import Config
    config = Config("sdk-x", base_uri=url, stream=False, send_events=False)
    client = ldclient.LDClient(config, start_wait=600)
    if not client.is_initialized():
        raise RuntimeError("not initialized")


def run_e2b(url, write):
    os.environ.update(E2B_API_URL=url, E2B_API_KEY="e2b_" + "0" * 40)
    from e2b import Sandbox
    if write:
        first(lambda: Sandbox.create(), lambda: Sandbox())
    else:
        listing = Sandbox.list()
        if hasattr(listing, "next_items"):
            listing.next_items()


def run_office365_rest_python_client(url, write):
    from office365.sharepoint.client_context import ClientContext
    from office365.runtime.auth.token_response import TokenResponse
    client = ClientContext(url).with_access_token(lambda: TokenResponse(access_token="x", token_type="Bearer"))
    client.load(client.web).execute_query()


def main():
    library, url, operation = sys.argv[1:4]
    name = "run_" + library.replace("-", "_")
    if name in globals():
        function = globals()[name]
    else:
        import pilot_adapters
        function = getattr(pilot_adapters, name)
    start = time.time()
    error = ""
    try:
        function(url, operation == "write")
    except BaseException as exc:
        try:
            error = f"{type(exc).__name__}: {exc}"[:300]
        except Exception:  # some libraries cannot print their own error
            error = type(exc).__name__
    result = {"start": start, "seconds": round(time.time() - start, 3), "error": error}
    print("@@" + json.dumps(result), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
