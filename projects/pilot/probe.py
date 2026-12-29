"""Pytest plugin: which tests call the library? With PROBE_BREAK=1 every call fails, which shows whether the tests would notice."""
import functools
import inspect
import json
import os

BREAK = os.environ.get("PROBE_BREAK") == "1"
current, calling, results = ["(setup)"], set(), {}


def watch(owner, name):
    function = getattr(owner, name)

    def note():
        calling.add(current[0])
        if BREAK:
            raise RuntimeError("library call broken on purpose")

    if inspect.iscoroutinefunction(function):
        @functools.wraps(function)
        async def wrapped(*args, **kwargs):
            note()
            return await function(*args, **kwargs)
    else:
        @functools.wraps(function)
        def wrapped(*args, **kwargs):
            note()
            return function(*args, **kwargs)
    setattr(owner, name, wrapped)


def install(update):
    if update == "redis":
        import redis
        import redis.asyncio
        watch(redis.Redis, "execute_command")
        watch(redis.client.Pipeline, "execute")
        watch(redis.asyncio.Redis, "execute_command")
    elif update in ("s3", "sqs"):
        import botocore.client
        watch(botocore.client.BaseClient, "_make_api_call")
    elif update == "gcs":
        import google.cloud._http
        from google.cloud.storage import blob
        watch(google.cloud._http.JSONConnection, "api_request")
        watch(blob.Blob, "_do_upload")
        watch(blob.Blob, "_do_download")
    elif update == "slack":
        from slack_sdk import WebClient
        from slack_sdk.web.async_client import AsyncWebClient
        watch(WebClient, "api_call")
        watch(AsyncWebClient, "api_call")
    elif update == "httpx":
        import httpx
        watch(httpx.Client, "send")
        watch(httpx.AsyncClient, "send")


install(os.environ["PROBE_UPDATE"])


def pytest_runtest_protocol(item, nextitem):
    current[0] = item.nodeid


def pytest_runtest_logreport(report):
    state = results.setdefault(report.nodeid, "passed")
    if report.failed:
        results[report.nodeid] = "failed"
    elif report.skipped and state == "passed":
        results[report.nodeid] = "skipped"


def pytest_sessionfinish(session):
    with open(os.environ["PROBE_OUT"], "w") as file:
        json.dump({"results": results, "calling": sorted(calling)}, file)
