"""Download the most used packages of npm, Maven Central and Go.

npm: the npm-high-impact list (downloads). Maven and Go publish no download counts,
so packages are ranked by the number of public repositories that depend on them (ecosyste.ms).
Usage: python3 rank.py npm|maven|go
Output: data/ranking_LANGUAGE.csv
"""
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request

NPM = "https://raw.githubusercontent.com/wooorm/npm-high-impact/main/lib/top-download.js"
API = "https://packages.ecosyste.ms/api/v1/registries/{}/packages?sort=dependent_repos_count&order=desc&per_page=100&page={}"
REGISTRY = {"maven": "repo1.maven.org", "go": "proxy.golang.org"}
TOP = 2000


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0 (package ranking for a study)"})
    for _ in range(8):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read().decode()
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            reset = float(error.headers.get("x-ratelimit-reset") or 0)
            pause = min(max(reset - time.time(), 60), 3700)
            print("rate limit, waiting", round(pause), "s", flush=True)
            time.sleep(pause + 5)
    raise RuntimeError("still limited")


def main():
    language = sys.argv[1]
    rows = []
    if language == "npm":
        names = re.findall(r"^\s*'([^']+)'", get(NPM), re.M)
        rows = [(i, n, "", "", "", "") for i, n in enumerate(names, 1)]
    else:
        for page in range(1, TOP // 100 + 1):
            for p in json.loads(get(API.format(REGISTRY[language], page))):
                rows.append((len(rows) + 1, p["name"], p["dependent_repos_count"], p["versions_count"],
                             (p["latest_release_published_at"] or "")[:10], (p["description"] or "").replace("\n", " ")[:150]))
            time.sleep(1)
    with open(f"data/ranking_{language}.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["rank", "package", "dependent_repos", "versions", "latest", "summary"])
        writer.writerows(rows)
    print(language, len(rows))


if __name__ == "__main__":
    main()
