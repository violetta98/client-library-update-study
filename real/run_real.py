"""Repeat selected confirmed changes against real servers instead of the local test server.

A small proxy stands between the client and the server. It passes requests through and injects the same faults,
so every client runs unchanged. Request changes are also tried on the server generation of the old client.
The script works in a copy of this folder, because the clients need keys that a real server accepts.
Usage: python3 real/run_real.py LANGUAGE [SERVER ...]       Output: ~/real_run/data/realSERVER_LANGUAGE/
MinIO is built from its public source, because its ready-made files are no longer offered: ~/real/bin/minio-RELEASE...
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_MINIO, NEW_MINIO = "minio-RELEASE.2021-06-17T00-10-46Z", "minio-RELEASE.2025-09-07T16-13-09Z"
ELASTIC = ["-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false", "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g"]
SERVERS = {  # name: (image and options, command, port)
    "redis5": (["redis:5"], [], 6379), "redis8": (["redis:8"], [], 6379),
    "elastic7": ([*ELASTIC, "elasticsearch:7.17.28"], [], 9200), "elastic8": ([*ELASTIC, "elasticsearch:8.19.3"], [], 9200),
    **{name: (["-e", "MINIO_ROOT_USER=minioadmin", "-e", "MINIO_ROOT_PASSWORD=minioadmin", "-v", f"{Path.home()}/real/bin:/bin2:ro",
               "client-update-languages"], [f"/bin2/{file}", "server", "/data"], 9000)
       for name, file in (("minio2021", OLD_MINIO), ("minio2025", NEW_MINIO))},
}
SERVICE = {"redis": ("redis5", "redis8"), "elastic": ("elastic7", "elastic8"), "minio": ("minio2021", "minio2025")}
CASES = {  # library: service, last release before the change, first one after it
    "python": [("redis", "redis", "5.3.0", "6.0.0"), ("redis", "redis", "7.4.1", "8.0.1"),
               ("elasticsearch", "elastic", "7.17.1", "8.0.0"), ("elasticsearch", "elastic", "8.19.3", "9.0.5"),
               ("elasticsearch", "elastic", "9.5.1", "9.6.0"),
               ("minio", "minio", "7.0.1", "7.0.2"), ("botocore", "minio", "1.35.99", "1.36.0"), ("botocore", "minio", "1.43.127", "1.44.0")],
    "node": [("ioredis", "redis", "5.11.1", "6.0.0"), ("@elastic/elasticsearch", "elastic", "7.13.0", "7.14.1"),
             ("@elastic/elasticsearch", "elastic", "8.13.1", "8.14.1"), ("@elastic/elasticsearch", "elastic", "8.18.2", "9.0.4"),
             ("minio", "minio", "7.1.4", "8.0.7")],
    "java": [("org.redisson:redisson", "redis", "3.47.0", "3.48.0"), ("org.redisson:redisson", "redis", "3.52.0", "4.0.0"),
             ("co.elastic.clients:elasticsearch-java", "elastic", "7.17.1", "8.0.0"), ("co.elastic.clients:elasticsearch-java", "elastic", "8.19.12", "9.0.8"),
             ("io.minio:minio", "minio", "7.0.2", "7.1.0"), ("io.minio:minio", "minio", "9.0.0", "9.0.1"),
             ("software.amazon.awssdk:s3", "minio", "2.29.52", "2.30.0"), ("software.amazon.awssdk:s3", "minio", "2.57.13", "2.58.0")],
    "go": [("github.com/redis/go-redis/v9", "redis", "v9.14.0", "v9.15.0"), ("github.com/elastic/go-elasticsearch", "elastic", "v7.11.0", "v7.12.0"),
           ("github.com/elastic/go-elasticsearch", "elastic", "v7.17.0", "v8.0.0"), ("github.com/minio/minio-go/v7", "minio", "v7.2.1", "v7.3.0"),
           ("github.com/aws/aws-sdk-go-v2/service/s3", "minio", "v1.114.9", "v1.114.10")],
}


def sh(*command, check=True):
    done = subprocess.run(command, capture_output=True, text=True)
    if check and done.returncode:
        raise SystemExit(f"{' '.join(command)[:200]}\n{done.stdout[-600:]}{done.stderr[-600:]}")
    return done.stdout


def copy_with_keys():
    """Real servers check the keys and the length of bucket names."""
    copy = Path.home() / "real_run"
    for old in copy.glob("*"):
        if old.name != "data":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "data", "bin", "__pycache__"), dirs_exist_ok=True)
    shutil.copytree(ROOT / "languages/data", copy / "languages/data", ignore=shutil.ignore_patterns("batches*"))
    (copy / "data").mkdir(exist_ok=True)
    key, bucket = "minioadmin", "bucket"
    changes = {
        "harness/adapters.py": [('access_key="x", secret_key="y"', f'access_key="{key}", secret_key="{key}"')],
        "harness/pilot_adapters.py": [('aws_access_key_id="x", aws_secret_access_key="y"', f'aws_access_key_id="{key}", aws_secret_access_key="{key}"')],
        "languages/node/adapters.mjs": [("accessKey: 'x', secretKey: 'y'", f"accessKey: '{key}', secretKey: '{key}'"), ("'buc'", f"'{bucket}'"),
                                       ("body: {a: 1}, document: {a: 1}", "[version()[0] < 8 ? 'body' : 'document']: {a: 1}")],
        **{f"languages/java/{name}": [('"a", "b"', f'"{key}", "{key}"')] for name in ("minio.java", "minio.2.java", "minio.3.java")},
        "languages/java/aws_s3.java": [('"a", "b"', f'"{key}", "{key}"'), ('bucket("b")', f'bucket("{bucket}")')],
        "languages/node/libraries.json": [("\"/buc/", f"\"/{bucket}/")],
        "languages/java/libraries.json": [("^/b/k", f"^/{bucket}/k")],
        "languages/go/libraries.json": [("\"/b/k", f"\"/{bucket}/k")],
    }
    for file in (copy / "languages/go").glob("*.go"):
        if "minio" in file.name or "s3" in file.name:
            changes[f"languages/go/{file.name}"] = [('"x", "y"', f'"{key}", "{key}"'), ('aws.String("b")', f'aws.String("{bucket}")')]
    for file, pairs in changes.items():
        text = (copy / file).read_text()
        for old, new in pairs:
            text = text.replace(old, new)
        (copy / file).write_text(text)
    return copy


def fill(name):
    """Wait until the server answers and store the one item that the clients read."""
    port = SERVERS[name][2]
    code = {
        "redis": f"import socket;s=socket.create_connection(('{name}',{port}));s.sendall(b'SET a 1\\r\\n');assert s.recv(9)[:3]==b'+OK'",
        "elastic": f"import urllib.request as u;u.urlopen(u.Request('http://{name}:{port}/a/_doc/1?refresh=true',b'{{\"a\":1}}',"
                   "{'Content-Type':'application/json'},method='PUT'))",
        "minio": f"import urllib.request as u;assert u.urlopen('http://{name}:{port}/minio/health/ready').status==200",
    }[name.rstrip("0123456789")]
    for _ in range(60):
        time.sleep(2)
        if subprocess.run(["docker", "run", "--rm", "--network", "real", "client-update-study", "python", "-c", code],
                          capture_output=True).returncode == 0:
            break
    else:
        raise SystemExit(name + " does not start")
    if name.startswith("minio"):
        sh("docker", "run", "--rm", "--network", "real", "-v", f"{ROOT}/real:/real:ro", "client-update-study", "python", "/real/put.py", f"{name}:{port}")


def main():
    language = sys.argv[1]
    cases = CASES[language]
    copy = copy_with_keys()
    os.chdir(copy)
    sh("docker", "network", "create", "--internal", "real", check=False)
    planned = {}
    for folder in (ROOT / "data").glob(f"*_{language}_versions.jsonl"):
        if folder.name.startswith("origin"):
            continue  # these install an old release with later packages
        for v in map(json.loads, folder.read_text().splitlines()):
            planned[v["library"], v["version"]] = v
    for service, servers in SERVICE.items():
        mine = [c for c in cases if c[1] == service]
        for server in servers if mine else ():
            if server not in (sys.argv[2:] or servers):
                continue
            name = f"real{server}_{language}"
            image, command, port = SERVERS[server]
            sh("docker", "rm", "-f", server, check=False)
            sh("docker", "run", "-d", "--name", server, "--network", "real", "--memory", "3g", *image, *command)
            fill(server)
            wanted = {(library, v) for library, _, old, new in mine for v in (old, new)}
            (copy / f"data/{name}_versions.jsonl").write_text("".join(json.dumps(planned[w]) + "\n" for w in sorted(wanted)))
            faults = ("ok", "reset", "stall", "once_reset") if server == servers[1] else ("ok",)
            (copy / f"data/{name}_cells.jsonl").write_text("".join(
                json.dumps({"library": l, "version": v, "operation": o, "fault": f}) + "\n"
                for l, v in sorted(wanted) for o in ("read", "write") for f in faults))
            print(server, sh("python3", "repeat_run.py", language, name, "4", "3").strip().replace("\n", " | "), flush=True)
            sh("docker", "rm", "-f", server)


if __name__ == "__main__":
    main()
