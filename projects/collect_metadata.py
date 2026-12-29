"""Save dependencies and repository links of the most downloaded PyPI packages.

This is the sampling frame for the study of dependent projects.
Usage: python collect_metadata.py 15000
Output: ../data/pypi_metadata.jsonl.gz
"""
import gzip
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

LIST_URL = "https://raw.githubusercontent.com/hugovk/top-pypi-packages/main/top-pypi-packages.min.json"


def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        return json.load(response)


def collect(item):
    rank, row = item
    for attempt in range(3):
        try:
            info = get_json(f"https://pypi.org/pypi/{row['project']}/json")
            break
        except Exception as error:
            if attempt == 2:
                return {"rank": rank, "package": row["project"], "error": str(error)[:80]}
    files = info["urls"]
    return {
        "rank": rank, "package": row["project"], "downloads": row["download_count"],
        "version": info["info"]["version"], "requires": info["info"]["requires_dist"] or [],
        "requires_python": info["info"]["requires_python"],
        "urls": info["info"]["project_urls"] or {}, "home": info["info"]["home_page"],
        "released": max((f["upload_time"][:10] for f in files), default=None),
        "has_sdist": any(f["packagetype"] == "sdist" for f in files),
    }


def main():
    top = get_json(LIST_URL)
    items = list(enumerate(top["rows"][:int(sys.argv[1])], 1))
    with ThreadPoolExecutor(24) as pool, gzip.open("../data/pypi_metadata.jsonl.gz", "wt") as out:
        errors = 0
        for record in pool.map(collect, items):
            errors += "error" in record
            out.write(json.dumps(record) + "\n")
    print(top["last_update"], len(items), "packages,", errors, "errors")


if __name__ == "__main__":
    main()
