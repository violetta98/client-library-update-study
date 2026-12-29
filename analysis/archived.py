"""Ask GitHub which of the studied repositories are archived: the libraries and all projects of RQ3 and RQ4.

Usage: python archived.py [REPOSITORY_LIST ...]     Output: ../data/archived.csv
Each list is a file with one "role,owner/name" per line. The search of GitHub names the archive status of many repositories
at once (10 requests a minute without an account). Repositories that it does not find (renamed or deleted) are asked one by one.
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

OUT = "../data/archived.csv"


def archived():
    """Names of the archived repositories, in lower case, old and new names."""
    with open(OUT) as file:
        rows = [r for r in csv.DictReader(file) if r["archived"] == "True"]
    return {r[k].lower() for r in rows for k in ("repository", "now") if r[k]}


def current_names():
    """The name that a repository has today: some were renamed or moved, and the catalogue still lists the old name too."""
    with open(OUT) as file:
        return {r["repository"].lower(): (r["now"] or r["repository"]).lower() for r in csv.DictReader(file)}


def get(url):
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"}), timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code in (404, 422, 451):
                return {}
            if error.code not in (403, 429):
                raise
            wait = max(20, int(error.headers.get("x-ratelimit-reset", 0)) - time.time() + 2)
            print(f"limit reached, waiting {wait:.0f} s", flush=True)
            time.sleep(wait)


def main():
    wanted = {}
    for path in sys.argv[1:]:
        for line in open(path):
            role, name = line.strip().split(",")
            wanted.setdefault(name.lower(), (name, set()))[1].add(role)
    rows = {}
    if os.path.exists(OUT):
        with open(OUT) as file:
            rows = {r["repository"].lower(): r for r in csv.DictReader(file)}
    todo = [name for name in wanted if name not in rows]

    def keep(key, name, item):
        rows[key] = {"repository": name, "now": item.get("full_name", ""), "archived": item.get("archived", "not found"),
                     "last push": item.get("pushed_at", "")[:10], "roles": ""}

    for i in range(0, len(todo), 30):
        part = todo[i:i + 30]
        query = urllib.parse.quote(" ".join("repo:" + wanted[n][0] for n in part) + " fork:true")
        for item in get(f"https://api.github.com/search/repositories?per_page=100&q={query}").get("items", []):
            if item["full_name"].lower() in part:
                keep(item["full_name"].lower(), wanted[item["full_name"].lower()][0], item)
        time.sleep(6.5)
    def save():
        for name, (_, roles) in wanted.items():
            if name in rows:
                rows[name]["roles"] = " ".join(sorted(roles | set(rows[name]["roles"].split())))
        with open(OUT, "w", newline="") as file:
            table = csv.DictWriter(file, ["repository", "now", "archived", "last push", "roles"])
            table.writeheader()
            table.writerows(rows[k] for k in sorted(rows))

    save()
    # The repositories that decide the main numbers come first.
    missing = sorted((n for n in todo if n not in rows), key=lambda n: (not wanted[n][1] & {"library", "tested", "own_code"}, n))
    print(len(todo), "asked,", len(missing), "not found by the search, now one by one", flush=True)
    for name in missing:
        keep(name, wanted[name][0], get(f"https://api.github.com/repos/{wanted[name][0]}"))
        save()
    print(sum(str(r["archived"]) == "True" for r in rows.values()), "of", len(rows), "are archived")


if __name__ == "__main__":
    main()
