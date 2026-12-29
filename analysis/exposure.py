"""How many public repositories depend on the libraries whose updates start to repeat a write?

Asks packages.ecosyste.ms once per library. The count covers every version of the library, so it is an upper bound for exposure.
Usage: python3 exposure.py     Output: ../data/exposure.csv
"""
import csv
import json
import time
import urllib.parse
import urllib.request

REGISTRY = {"python": "pypi.org", "node": "npmjs.org", "java": "repo1.maven.org", "go": "proxy.golang.org"}


def main():
    rows = []
    for language, registry in REGISTRY.items():
        updates = {}
        for r in csv.DictReader(open(f"../data/duplicates_{language}.csv")):
            if r["change"] == "repeats now":
                updates.setdefault(r["library"], []).append(f"{r['old']}>{r['new']}")
        for library, steps in sorted(updates.items()):
            url = f"https://packages.ecosyste.ms/api/v1/registries/{registry}/packages/{urllib.parse.quote(library, safe='')}"
            request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
            try:
                found = json.load(urllib.request.urlopen(request, timeout=30))
            except OSError as problem:
                found = {}
                print(library, problem)
            rows.append({"language": language, "library": library, "updates": " ".join(steps),
                         "dependent repositories": found.get("dependent_repos_count"), "dependent packages": found.get("dependent_packages_count"),
                         "downloads": found.get("downloads"), "period": found.get("downloads_period")})
            time.sleep(1)
    with open("../data/exposure.csv", "w", newline="") as f:
        table = csv.DictWriter(f, rows[0])
        table.writeheader()
        table.writerows(rows)
    print(len(rows), "libraries,", sum(len(r["updates"].split()) for r in rows), "updates")
    for r in sorted(rows, key=lambda r: -(r["dependent repositories"] or 0)):
        print(*r.values(), sep=" | ")


main()
