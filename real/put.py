"""Create the bucket and the small objects that the clients read: python put.py HOST:PORT (keys minioadmin/minioadmin)."""
import datetime
import hashlib
import hmac
import sys
import urllib.request


def put(host, path, body=b""):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    scope = f"{now[:8]}/us-east-1/s3/aws4_request"
    digest = hashlib.sha256(body).hexdigest()
    names = "host;x-amz-content-sha256;x-amz-date"
    request = f"PUT\n{path}\n\nhost:{host}\nx-amz-content-sha256:{digest}\nx-amz-date:{now}\n\n{names}\n{digest}"
    text = f"AWS4-HMAC-SHA256\n{now}\n{scope}\n{hashlib.sha256(request.encode()).hexdigest()}"
    key = b"AWS4minioadmin"
    for part in scope.split("/"):
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    signature = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    headers = {"x-amz-date": now, "x-amz-content-sha256": digest,
               "Authorization": f"AWS4-HMAC-SHA256 Credential=minioadmin/{scope}, SignedHeaders={names}, Signature={signature}"}
    urllib.request.urlopen(urllib.request.Request(f"http://{host}{path}", body, headers, method="PUT"))


put(sys.argv[1], "/bucket")
for name in ("k", "key", "o"):
    put(sys.argv[1], "/bucket/" + name, b"a")
