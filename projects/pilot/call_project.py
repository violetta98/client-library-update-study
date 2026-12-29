"""Call the project's own public function with the old or the new library and record what the service sees.

For Redis, a proxy passes everything on to a real server and drops the connection once, after the server has done the write
and before the client gets the answer. For HTTP services, a small server records the requests.
Usage (in the container, without a network): /srv/PAIR/SIDE/bin/python call_project.py PAIR
"""
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

name, out, requests = sys.argv[1], {}, []


def proxy(commands):
    listener, state = socket.create_server(("127.0.0.1", 0)), {"dropped": False}

    def handle(client):
        server = socket.create_connection(("127.0.0.1", 6379))
        try:
            while data := client.recv(65536):
                hit = any(b"\r\n" + c + b"\r\n" in data.upper() for c in commands)
                server.sendall(data)
                time.sleep(0.05)
                answer = server.recv(1 << 20)
                if hit and not state["dropped"]:
                    state["dropped"] = True
                    client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                    break
                client.sendall(answer)
        except OSError:
            pass
        client.close()
        server.close()

    def accept():
        while True:
            threading.Thread(target=handle, args=(listener.accept()[0],), daemon=True).start()
    threading.Thread(target=accept, daemon=True).start()
    return listener.getsockname()[1]


class Service(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def answer(self):
        if self.headers.get("expect", "").lower() == "100-continue":
            pass  # the base class has answered it
        if "chunked" in self.headers.get("transfer-encoding", ""):
            body = b""
            while size := int(self.rfile.readline().split(b";")[0], 16):
                body += self.rfile.read(size + 2)[:-2]
            self.rfile.readline()
        else:
            body = self.rfile.read(int(self.headers.get("content-length", 0)))
        skip = ("host", "user-agent", "date", "authorization", "amz-sdk-invocation-id", "x-goog-api-client", "x-amz-date", "x-amz-content-sha256", "x-goog-gcs-idempotency-token")
        requests.append({"method": self.command, "path": self.path[:90].split("&upload_id")[0],
                         "headers": {k.lower(): v[:70] for k, v in self.headers.items() if k.lower() not in skip}, "body": body.decode("latin1")[:300]})
        kind, reply = "application/json", b'{"ok":true,"name":"b","kind":"x","id":"1","bucket":"b","metadata":{},"results":[],"items":[]}'
        if "x-amz-target" in self.headers:
            reply = b'{"MessageId":"1","MD5OfMessageBody":"0cc175b9c0f1b6a831c399e269772661"}'
        elif self.path.startswith("/bk"):
            kind, reply = "text/xml", b""
        elif "Action=" in body.decode("latin1"):
            kind, reply = "text/xml", (b"<SendMessageResponse><SendMessageResult><MessageId>1</MessageId></SendMessageResult>"
                                       b"<ResponseMetadata><RequestId>a</RequestId></ResponseMetadata></SendMessageResponse>")
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("ETag", '"a"')
        if "uploadType=resumable" in self.path:
            self.send_header("Location", f"http://{self.headers['host']}/upload/rest")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(reply)

    do_GET = do_PUT = do_POST = do_HEAD = do_DELETE = do_PATCH = answer

    def log_message(self, *args):
        pass


def attempt(function):
    try:
        function()
        out["program sees"] = "success"
    except Exception as error:
        out["program sees"] = f"error: {type(error).__name__}"


def google(url):
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import storage
    return storage.Client(project="p", credentials=AnonymousCredentials(), client_options={"api_endpoint": url})


def text_file():
    path = tempfile.mktemp()
    open(path, "w").write("hello")
    return path


def with_redis():
    import redis
    subprocess.Popen(["redis-server", "--save", "", "--dir", "/tmp"], stdout=subprocess.DEVNULL)
    time.sleep(1)
    real = redis.Redis()
    if name == "rq":  # the whole way: add a task, then let a worker run the queue
        from rq import Queue, SimpleWorker
        ran = tempfile.mktemp()
        queue = Queue("q", connection=redis.Redis(port=proxy([b"RPUSH", b"LPUSH"])))
        attempt(lambda: queue.enqueue("os.system", f"echo x >> {ran}"))
        out["stored"] = real.llen("rq:queue:q")
        SimpleWorker([Queue("q", connection=real)], connection=real).work(burst=True, logging_level="ERROR")
        out["task ran"] = len(open(ran).read().split()) if os.path.exists(ran) else 0
    elif name == "huey":
        from huey import RedisHuey
        huey = RedisHuey("q", port=proxy([b"LPUSH", b"RPUSH", b"ZADD"]))
        task = huey.task()(lambda x: x)
        attempt(lambda: task(1))
        out["stored"] = real.llen(huey.storage.queue_key)
    elif name == "dramatiq":
        import dramatiq
        from dramatiq.brokers.redis import RedisBroker
        dramatiq.set_broker(RedisBroker(port=proxy([b"EVALSHA"])))
        actor = dramatiq.actor(lambda x: None, actor_name="pay")
        attempt(lambda: actor.send(1))
        out["stored"] = real.llen("dramatiq:default")
    elif name == "django-redis":
        import django
        from django.conf import settings
        port = proxy([b"INCRBY", b"INCR", b"EVAL", b"EVALSHA"])
        settings.configure(CACHES={"default": {"BACKEND": "django_redis.cache.RedisCache", "LOCATION": f"redis://127.0.0.1:{port}/0"}})
        django.setup()
        from django.core.cache import cache
        cache.set("a", 10)
        attempt(lambda: cache.incr("a", 1))
        out["counter that started at 10"] = int(real.get(":1:a"))
    elif name == "flask-caching":
        from flask import Flask
        from flask_caching import Cache
        app = Flask("x")
        cache = Cache(app, config={"CACHE_TYPE": "RedisCache", "CACHE_REDIS_HOST": "127.0.0.1", "CACHE_REDIS_PORT": proxy([b"SETEX", b"SET"])})
        with app.app_context():
            attempt(lambda: cache.set("k", "v"))


def with_http():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    if name.startswith("smart-open"):
        import smart_open
        if name.endswith("s3"):
            import boto3
            target, options = "s3://bk/k", {"client": boto3.client("s3", endpoint_url=url), "multipart_upload": False}
        else:
            target, options = "gs://b/o", {"client": google(url)}

        def call():
            with smart_open.open(target, "wb", transport_params=options) as file:
                file.write(b"hello")
    elif name == "cloudpathlib-s3":
        from cloudpathlib import S3Client
        client = S3Client(endpoint_url=url, aws_access_key_id="x", aws_secret_access_key="y")
        call = lambda: client._upload_file(text_file(), client.CloudPath("s3://bk/k"))
    elif name == "cloudpathlib-gcs":
        from cloudpathlib import GSClient
        client = GSClient(storage_client=google(url))
        call = lambda: client._upload_file(text_file(), client.CloudPath("gs://b/o"))
    elif name.startswith("django-storages"):
        from django.conf import settings
        settings.configure()
        from django.core.files.base import ContentFile
        if name.endswith("s3"):
            from storages.backends.s3 import S3Storage
            storage = S3Storage(bucket_name="bk", endpoint_url=url, access_key="x", secret_key="y", file_overwrite=True)
        else:
            from storages.backends.gcloud import GoogleCloudStorage
            storage = GoogleCloudStorage(bucket_name="b", project_id="p")
            storage._client = google(url)
            storage._bucket = storage._client.bucket("b")
        call = lambda: storage.save("k", ContentFile(b"hello"))
    elif name == "slack-bolt":
        from slack_bolt import App
        from slack_sdk import WebClient
        app = App(client=WebClient("xoxb-x", base_url=url + "/"), signing_secret="s", token_verification_enabled=False)
        call = lambda: app.client.conversations_list().data
    elif name == "notion-client":
        from notion_client import Client
        call = lambda: Client(auth="x", base_url=url).pages.create(parent={"page_id": "a"}, properties={"t": "é"})
    elif name == "kombu":
        from kombu import Connection
        options = {"is_secure": False, "region": "us-east-1", "predefined_queues": {"q": {"url": url + "/q"}}}
        connection = Connection(f"sqs://x:y@{url[7:]}//", transport_options=options)
        message = {"body": "a", "properties": {"delivery_info": {}, "delivery_tag": "1"}}
        call = lambda: connection.channel()._put("q", message)
    attempt(call)
    time.sleep(0.5)
    out["requests"] = json.loads(json.dumps(requests).replace(url[7:], "HOST"))


(with_redis if name in ("rq", "huey", "dramatiq", "django-redis", "flask-caching") else with_http)()
print("RESULT " + json.dumps(out, ensure_ascii=False), flush=True)
os._exit(0)
