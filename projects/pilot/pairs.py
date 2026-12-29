"""The 14 pairs of the pilot: a project, an update of one library, and the tests that concern this library."""
UPDATES = {  # name: packages with the old and the new version
    "redis": (["redis==5.3.1"], ["redis==6.0.0"]),
    "gcs": (["google-cloud-storage==3.10.1"], ["google-cloud-storage==3.11.0"]),
    "s3": (["boto3==1.35.99", "botocore==1.35.99"], ["boto3==1.36.0", "botocore==1.36.0"]),
    "sqs": (["boto3==1.34.10", "botocore==1.34.10"], ["boto3==1.34.162", "botocore==1.34.162"]),
    "slack": (["slack_sdk==3.47.0"], ["slack_sdk==3.48.0"]),
    "httpx": (["httpx==0.27.2"], ["httpx==0.28.1"]),
}
SMART_OPEN = "smart-open[all]==10.1.0 pytest moto[server]>=5 responses numpy flake8 pyopenssl pytest-rerunfailures pytest-timeout"
CLOUDPATHLIB = ("cloudpathlib[all]==0.26.0 pytest<9.1 pytest-cases pytest-rerunfailures pydantic pillow psutil shortuuid tenacity "
                "python-dotenv pandas tqdm azure-identity numpy pytest-xdist")
STORAGES = "django-storages[s3,google]==1.14.6 django<5.2 pytest moto<5 cryptography rsa"
SETTINGS = {"DJANGO_SETTINGS_MODULE": "tests.settings"}
PAIRS = {  # name: update, repository, tag, packages, tests, environment
    "rq": ("redis", "rq/rq", "v3.1", "rq==3.1.0 pytest psutil", ["tests"], {}),
    "django-redis": ("redis", "jazzband/django-redis", "7.0.0", "django-redis==7.0.0 django pytest pytest-mock pytest-django pytest-xdist msgpack lz4 hiredis",
                     ["tests", "-k", "not sentinel and not usock"], {}),
    "huey": ("redis", "coleifer/huey", "3.5.5", "huey==3.5.5 pytest", ["huey/tests"], {}),
    "dramatiq": ("redis", "Bogdanp/dramatiq", "v2.2.1", "dramatiq==2.2.1 pytest pika pylibmc pytest-benchmark freezegun pytest-rerunfailures",
                 ["tests/test_redis.py"], {}),
    "flask-caching": ("redis", "pallets-eco/flask-caching", "v2.5.1", "flask-caching==2.5.1 flask pytest pytest-asyncio pytest-xprocess asgiref pylibmc",
                      ["tests", "-o", "asyncio_default_fixture_loop_scope=function"], {}),
    "slack-bolt": ("slack", "slackapi/bolt-python", "v1.31.2", "slack-bolt==1.31.2 pytest pytest-asyncio aiohttp asgiref",
                   ["tests/slack_bolt", "tests/scenario_tests", "tests/slack_bolt_async", "tests/scenario_tests_async"], {}),
    "smart-open-s3": ("s3", "piskvorky/smart_open", "v10.1.0", SMART_OPEN, ["tests/test_s3.py", "tests/test_s3_version.py", "tests/test_smart_open.py"], {}),
    "smart-open-gcs": ("gcs", "piskvorky/smart_open", "v10.1.0", SMART_OPEN, ["tests/test_gcs.py", "tests/test_smart_open.py"], {}),
    "cloudpathlib-gcs": ("gcs", "drivendataorg/cloudpathlib", "v0.26.0", CLOUDPATHLIB, ["tests", "-k", "gs or Gs or GS"], {}),
    "cloudpathlib-s3": ("s3", "drivendataorg/cloudpathlib", "v0.26.0", CLOUDPATHLIB, ["tests", "-k", "s3 or S3"], {}),
    "django-storages-s3": ("s3", "jschneier/django-storages", "1.14.6", STORAGES, ["tests/test_s3.py"], SETTINGS),
    "django-storages-gcs": ("gcs", "jschneier/django-storages", "1.14.6", STORAGES, ["tests/test_gcloud.py"], SETTINGS),
    "notion-client": ("httpx", "ramnes/notion-sdk-py", "3.1.0", "notion-client==3.1.0 pytest pytest-asyncio pytest-vcr vcrpy pytest-mock pytest-timeout",
                      ["tests"], {"NOTION_TOKEN": "secret_x"}),
    "kombu": ("sqs", "celery/kombu", "v5.7.0", "kombu==5.7.0 boto3 pycurl urllib3 pytest hypothesis pytest-freezer Pyro4",
              ["t/unit/transport/SQS", "t/unit/asynchronous/aws"], {}),
}
