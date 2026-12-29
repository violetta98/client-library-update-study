"""Decide whether two releases of a library behave differently.

Requests: compare normalised requests of successful calls. A field that differs
between two runs of the same version is noise and is ignored. Bodies and queries
are split into single values, so that one random value does not hide the others.
Failures: the rule from the protocol, section 5.3.
"""
import base64
import gzip
import json
import re
from urllib.parse import parse_qsl, urlsplit

IGNORED_HEADERS = {
    "user-agent", "accept-language", "connection", "content-length", "host", "date", "x-ms-date",
    "traceparent", "tracestate", "baggage",
}
# Client telemetry: names of the SDK, its version, platform, and retry counters.
TELEMETRY = re.compile(r"telemetry|^x-stainless|^x-goog-api-client|sdk-(version|invocation)|"
                       r"client-(version|info|name|meta)|runtime|platform|^x-fern|request-id|^amz-sdk|"
                       r"user-agent|^x-reducto|sdkversion|sdk-(info|handled)|gcsfs-features|deepgram-session|^x-looker-appid|"
                       r"^(ably-agent|x-ably-lib|auth0-client|client_app_(id|version)|lang_version|request-source|x-client-source)$|"
                       r"^x-(dashscope-sdk|acs-credentials-provider|meilisearch-client|sdk-core|ms-useragent|goog-otel|langfuse-sdk)|"
                       r"^x-(trino|presto)-source$|^x-ms-(activity|client)-id|^x-cloud-trace|^(x-)?b3$|launchdarkly-instance|"
                       r"^posthog-(attempt|request-timestamp)|blob-request-attempt|clickhouse-query-id")
# The same in bodies: which SDK and machine sent the data.
BODY_TELEMETRY = re.compile(r"clientLibrary|sdkVersion|\.contexts\.|stacktrace|CLIENT_APP_VERSION|\.runtime\.|\.(device|app|sdk|modules|notifier|CLIENT_ENVIRONMENT)\b|\.(\$?(python|lib|mp_lib|os)(_\w+)?)$")
MASKS = [
    (re.compile(r"127\.0\.0\.1:\d+|localhost:\d+"), "HOST"),
    (re.compile(r"[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}", re.I), "UUID"),
    (re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:?\d\d)?"), "TIME"),
    (re.compile(r"\d{8}T\d{6}Z"), "TIME"),
    (re.compile(r"\b1[6-9]\d{8}(\.\d+|\d{3})?\b"), "TIME"),
    (re.compile(r'(?<=")[0-9a-f]{12}(?=")'), "CONTAINER"),  # Docker uses it as the host name
    (re.compile(r"(?<=[Ss]ignature=)[0-9A-Za-z%+/=]+"), "SIGNATURE"),
    (re.compile(r"boundary=\S+"), "boundary=B"),
    (re.compile(r"Apache-HttpClient/[\d.]+"), "Apache-HttpClient"),  # in "Via"
    (re.compile(r"[?&]application_name=pkg[^&\s\"]*"), ""),
]


def mask(text, version):
    for pattern, name in MASKS:
        text = pattern.sub(name, text)
    version = re.sub(r"^v|\+.*$|\.RELEASE$", "", version)  # v1.2.3+incompatible and 1.2.3.RELEASE
    if version:  # whole numbers only: 9.0 must not match 19.0 or 9.0.1
        text = re.sub(rf"(?<![\d.]){re.escape(version)}(?!\.?\d)", "VERSION", text)
    return text


def unpack(body):
    """Bodies are stored as latin-1 text; decompress gzip."""
    if body.startswith("\x1f\x8b"):
        try:
            return gzip.decompress(body.encode("latin1")).decode("utf-8", "replace")
        except (OSError, EOFError):
            pass
    return body


def leaves(value, path="$"):
    """Yield (path, value) for every single value of a JSON document."""
    if isinstance(value, dict) and str(value.get("key", "")).startswith("telemetry.sdk."):
        return  # OpenTelemetry names the SDK and its version in every message
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from leaves(item, f"{path}.{key}")
    elif isinstance(value, list) and value:
        for i, item in enumerate(value):
            yield from leaves(item, f"{path}[{i}]")
    else:
        yield path, json.dumps(value)


def multipart_values(body, boundary):
    """The parts of a multipart body, by the name of the field or by position."""
    values = {}
    for i, part in enumerate(body.split("--" + boundary)[1:-1]):
        head, _, content = part.strip("\r\n").partition("\r\n\r\n")
        name = re.search(r'\bname="([^"]*)"', head)
        name = name[1] if name else str(i)
        values[f"part {name} head"] = head
        for path, value in body_values(content).items():
            values[f"part {name}{path.removeprefix('$')}"] = value
    return values


def body_values(body):
    """Split a JSON body, or a body of JSON lines, into single values."""
    body = re.sub(r"(?<=[:,\[])(\s*)TIME(?=\s*[,}\]])", r'\1"TIME"', body)  # a masked number is no longer JSON
    try:
        return dict(leaves(json.loads(body)))
    except ValueError:
        pass
    try:
        lines = [json.loads(line) for line in body.splitlines() if line.strip()]
        return dict(leaves(lines)) if lines else {"": body}
    except ValueError:
        return {"": body}


def query_values(value, version):
    """Some clients put a JSON document, plain or in base64, into the query or a form."""
    if value[:1] in ("{", "["):
        try:
            return dict(leaves(json.loads(re.sub(r"(?<=[:,\[])(\s*)TIME(?=\s*[,}\]])", r'\1"TIME"', mask(value, version))), " $"))
        except ValueError:
            pass
    if len(value) > 20 and re.fullmatch(r"[A-Za-z0-9+/=_-]+", value):
        try:
            text = base64.b64decode(value + "=" * (-len(value) % 4)).decode()
            return dict(leaves(json.loads(mask(text, version)), " $"))
        except ValueError:
            pass
    return {"": value}


def headers_of(request, version):
    kept = {}
    for name, value in request["headers"]:
        if name in IGNORED_HEADERS or TELEMETRY.search(name):
            continue
        if name == "accept-encoding":
            value = ", ".join(sorted(v.strip() for v in value.split(",")))
        if name == "authorization" and not value.lower().startswith(("bearer", "basic", "token")):
            value = value.split(" ")[0]  # signature schemes: keep only the scheme
        kept["header " + name] = mask(value, version)
    return kept


def only_telemetry(request):
    """Requests that only report the client: CLIENT SETINFO of Redis and the telemetry address of Snowflake."""
    return request["method"] == "CLIENT" and request["body"].lower().startswith("setinfo") or \
        request["path"].startswith("/telemetry/")


def describe(run, version):
    """Turn a successful run into {field: value}, one entry per comparable part."""
    requests = [request for request in run["requests"] if not only_telemetry(request)]
    fields = {"number of requests": str(len(requests))}
    for i, request in enumerate(requests):
        parts = urlsplit(request["path"])
        body = mask(unpack(request["body"]), version)
        query = mask(parts.query, version)
        values = {
            "method": request["method"], "path": mask(parts.path, version),
            "query bytes": query, "body bytes": body, **headers_of(request, version),
        }
        kind = dict(request["headers"]).get("content-type", "")
        boundary = re.search(r'boundary="?([^";]+)', kind)
        form = kind.startswith("application/x-www-form-urlencoded") and parse_qsl(unpack(request["body"]), True)
        texts = [("query meaning", name, value) for name, value in sorted(parse_qsl(query, True))]
        if form:
            texts += [("body meaning", name, mask(value, version)) for name, value in sorted(form)]
        else:
            split = multipart_values(mask(unpack(request["body"]).replace(boundary[1], "B"), version), "B") if boundary else body_values(body)
            for path, value in split.items():
                if not BODY_TELEMETRY.search(path):
                    values[f"body meaning {path}".strip()] = value
        for place, name, value in texts:
            for path, part in query_values(value, version).items():
                key = f"{place} {name}{path}"
                if not BODY_TELEMETRY.search(path):
                    values[key] = f"{values[key]}, {part}" if key in values else part
        for name, value in values.items():
            fields[f"{i}: {name}"] = value
    return fields


def compare_fields(old, new):
    """Return {field: (before, after)}; fields that vary within one version are noise."""
    changed = {}
    for name in sorted(set().union(*old, *new)):
        a = {d.get(name) for d in old}
        b = {d.get(name) for d in new}
        if len(a) == 1 and len(b) == 1 and a != b:
            changed[name] = (str(a.pop()), str(b.pop()))
        elif a == {None} and None not in b:
            changed[name] = ("None", "(varies)")  # a new field with a random value
        elif b == {None} and None not in a:
            changed[name] = ("(varies)", "None")
    return changed


def request_changes(old_runs, new_runs):
    """Return the fields that are stable within each version but differ between them.

    A field must differ both with and without hiding the library version. Otherwise a
    number that only looks like the version would count as a change.
    """
    hidden = compare_fields([describe(r, r["version"]) for r in old_runs], [describe(r, r["version"]) for r in new_runs])
    plain = compare_fields([describe(r, "") for r in old_runs], [describe(r, "") for r in new_runs])
    return [(name, *values) for name, values in hidden.items() if name in plain]


def attempts_differ(a, b):
    """Up to 10 attempts every difference counts; above that, only more than 20%.

    Clients that retry with random pauses until a deadline make, for example, 201 or 203
    attempts with the same version.
    """
    return a != b and (max(a, b) <= 10 or abs(a - b) > 0.2 * max(a, b))


def cut_off_differ(a, b):
    if min(a, b) > 5000:
        return False  # both retry without any pause; how fast they do it says nothing
    return abs(a - b) > 1 and abs(a - b) > 0.2 * max(a, b)


def failure_change(old, new):
    """Name the first difference in failure behaviour, or return an empty string."""
    if old["fault"] == "once_reset":
        return "outcome" if bool(old["error"]) != bool(new["error"]) else ""
    if attempts_differ(old["attempts"], new["attempts"]):
        # Both runs were cut off at the same limit: one attempt more or less is only a matter of timing.
        if not (old["censored"] and new["censored"]) or cut_off_differ(old["attempts"], new["attempts"]):
            return "attempts"
    if old["fault"] == "stall":
        if old["censored"] != new["censored"]:
            return "limit appeared or disappeared"
        a, b = first_wait(old), first_wait(new)
        if a is not None and b is not None and abs(a - b) > 2 and abs(a - b) > 0.2 * max(a, b):
            return "waiting limit"
    return ""


def first_wait(run):
    """Time the first attempt waited: until the second attempt or until return."""
    if run["censored"] and not run["gaps"]:
        return None
    return run["gaps"][0] if run["gaps"] else run["block_s"]
