"""Choose versions and install each one into its own directory.

The version is the last patch of every minor line since 2020, at most the 40
most recent lines. Dependencies are resolved as of the day after the release.

Usage: python install.py latest [library ...]   install the newest version of each library
       python install.py plan                    only write ../data/versions_plan.jsonl
       python install.py plan-pilot              the same for the pilot: ../data/versions_pilot.jsonl
       python install.py batch FILE              install the versions listed in FILE, in place
Needs network access. Output: /envs/LIBRARY/VERSION and versions_*.jsonl
"""
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from packaging.version import Version

from adapters import OPERATIONS
from pilot_adapters import PILOT_OPERATIONS

ENVS = "/envs"
MAX_LINES = 40
# Packages an adapter needs beside the library itself.
EXTRA = {
    "oci": ["cryptography"], "opentelemetry-exporter-otlp-proto-http": ["opentelemetry-sdk"],
    "google-api-python-client": ["httplib2"], "tritonclient": ["tritonclient[http]"],
    **{name: ["setuptools<81"] for name in (  # later ones have no pkg_resources
        "hubspot-api-client", "mlflow-skinny", "web3", "google-cloud-translate", "gcloud-aio-auth", "qdrant-client")},
    "microsoft-kiota-http": ["httpx[http2]", "urllib3"], "msgraph-core": ["httpx[http2]", "requests"],
}


def releases(library):
    """Return {version: upload time} of final, non-yanked releases since 2020."""
    with urllib.request.urlopen(f"https://pypi.org/pypi/{library}/json", timeout=60) as response:
        data = json.load(response)["releases"]
    found = {}
    for text, files in data.items():
        times = [f["upload_time"] for f in files if not f["yanked"]]
        if re.fullmatch(r"\d+(\.\d+)*(\.post\d+)?", text) and times and min(times) >= "2020":
            found[text] = min(times)
    return found


def last_patches(versions):
    lines = {}
    for text in sorted(versions, key=Version):
        release = Version(text).release + (0,)
        lines[release[:2]] = text
    return list(lines.values())[-MAX_LINES:]


def install(job):
    library, version, uploaded = job
    target = f"{ENVS}/{library}/{version}"
    record = {"library": library, "version": version, "released": uploaded}
    if os.path.exists(f"{target}/.python"):
        return dict(record, python=open(f"{target}/.python").read(), error="")
    limit = datetime.datetime.fromisoformat(uploaded) + datetime.timedelta(days=1)
    for python in os.environ.get("PYTHONS", "3.10 3.12").split():
        for wheels in (["--only-binary", ":all:"], []):
            command = ["uv", "pip", "install", "-q", "--compile-bytecode", "--python", python, "--target", target,
                       "--exclude-newer", limit.strftime("%Y-%m-%dT%H:%M:%SZ"), *wheels,
                       f"{library}=={version}", *EXTRA.get(library, [])]
            try:
                done = subprocess.run(command, capture_output=True, text=True, timeout=600)
            except subprocess.TimeoutExpired:
                continue
            if done.returncode == 0:
                with open(f"{target}/.python", "w") as f:
                    f.write(python)
                return dict(record, python=python, error="")
    return dict(record, python="", error=done.stderr[-300:])


def choose(names, latest_only):
    with ThreadPoolExecutor(8) as pool:
        found = dict(zip(names, pool.map(releases, names)))
    jobs = []
    for library in names:
        chosen = last_patches(found[library])
        for version in chosen[-1:] if latest_only else chosen:
            jobs.append((library, version, found[library][version]))
    return jobs


def install_all(jobs, path):
    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(install, jobs))
    with open(path, "w") as out:
        for record in records:
            out.write(json.dumps(record) + "\n")
            if record["error"]:
                print("FAILED", record["library"], record["version"], record["error"][-160:].replace("\n", " "))


def main():
    mode, rest = sys.argv[1], sys.argv[2:]
    if mode == "latest":
        install_all(choose(rest or list(OPERATIONS), True), "../data/versions_latest.jsonl")
    elif mode in ("plan", "plan-pilot"):
        jobs = choose(list(OPERATIONS if mode == "plan" else PILOT_OPERATIONS), False)
        with open("../data/versions_plan.jsonl" if mode == "plan" else "../data/versions_pilot.jsonl", "w") as out:
            for library, version, uploaded in jobs:
                out.write(json.dumps({"library": library, "version": version, "released": uploaded}) + "\n")
        print(len(jobs), "versions of", len({j[0] for j in jobs}), "libraries")
    else:
        planned = [json.loads(line) for line in open(rest[0])]
        install_all([(p["library"], p["version"], p["released"]) for p in planned], rest[0])


if __name__ == "__main__":
    main()
