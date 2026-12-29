"""Screen the most downloaded PyPI packages with the automatic selection rules.

Rule 1: rank up to MAX_RANK in hugovk/top-pypi-packages.
Rule 2: at least 10 non-yanked final releases since January 2020.
Rule 3: the latest release is from 2025 or later.
Network filter: the package directly depends on a known network library.

Usage: python screen.py MAX_RANK
Output: ../data/screening_auto.csv
"""
import csv
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

LIST_URL = "https://raw.githubusercontent.com/hugovk/top-pypi-packages/main/top-pypi-packages.min.json"
NETWORK = {
    "requests", "httpx", "httpx2", "urllib3", "aiohttp", "httplib2", "grpcio",
    "websockets", "websocket-client", "botocore", "boto3", "google-api-core",
    "google-cloud-core", "azure-core", "msrest", "tornado", "pycurl", "httpcore",
    "requests-oauthlib", "requests-toolbelt", "elastic-transport", "niquests",
}


def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except Exception:
            if attempt == 2:
                raise


def normal(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def screen(item):
    rank, name = item
    try:
        data = get_json(f"https://pypi.org/pypi/{name}/json")
    except Exception as error:
        return {"rank": rank, "package": name, "decision": "error", "reason": str(error)[:60]}
    dates = []
    for version, files in data["releases"].items():
        if not re.fullmatch(r"\d+(\.\d+)*(\.post\d+)?", version):
            continue
        times = [f["upload_time"][:10] for f in files if not f["yanked"]]
        if times and min(times) >= "2020-01-01":
            dates.append(min(times))
    needs = set()
    for text in data["info"]["requires_dist"] or []:
        if "extra ==" not in text:
            needs.add(normal(re.match(r"[A-Za-z0-9._-]+", text).group()))
    network = sorted(needs & NETWORK)
    if len(dates) < 10:
        decision, reason = "excluded", "fewer than 10 releases"
    elif max(dates) < "2025-01-01":
        decision, reason = "excluded", "no release since 2025"
    elif not network:
        decision, reason = "excluded", "no direct network dependency"
    else:
        decision, reason = "manual", ""
    return {
        "rank": rank, "package": name, "releases": len(dates),
        "last_release": max(dates, default=""), "network": " ".join(network),
        "decision": decision, "reason": reason,
        "summary": (data["info"]["summary"] or "").replace("\n", " ")[:110],
    }


def main():
    max_rank = int(sys.argv[1])
    top = get_json(LIST_URL)
    print("list date:", top["last_update"])
    items = [(i, row["project"]) for i, row in enumerate(top["rows"][:max_rank], 1)]
    with ThreadPoolExecutor(24) as pool:
        rows = list(pool.map(screen, items))
    fields = ["rank", "package", "releases", "last_release", "network", "decision", "reason", "summary"]
    with open("../data/screening_auto.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)
    for decision in ("manual", "excluded", "error"):
        print(decision, sum(r["decision"] == decision for r in rows))


if __name__ == "__main__":
    main()
