"""Find public projects that use a library with a confirmed change.

Source: the dependents listed by packages.ecosyste.ms, for all four languages. One record per repository.
A Go module of a later major version has its own name: write it as LIBRARY=MODULE.
Usage: python3 candidates.py LANGUAGE LIBRARY [LIBRARY ...]     Output: ../data/projects_LANGUAGE.jsonl (appended)
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REGISTRIES = {"python": "pypi.org", "node": "npmjs.org", "java": "repo1.maven.org", "go": "proxy.golang.org"}
API = "https://packages.ecosyste.ms/api/v1/registries"
PAGES = 5  # of 100 dependents; the most used ones first
ACTIVE = "2025-12-27"  # a push in the last 12 months


def get(url):
    for pause in (5, 20, 60, 180, 0):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return []
        except (OSError, ValueError):
            pass
        time.sleep(pause)
    return None


def dependents(language, library):
    order = "downloads" if language in ("python", "node") else "dependent_repos_count"
    for page in range(1, PAGES + 1):
        name = urllib.parse.quote(library, safe="")
        found = get(f"{API}/{REGISTRIES[language]}/packages/{name}/dependent_packages"
                    f"?per_page=100&page={page}&sort={order}&order=desc")
        if found is None:
            print("no answer:", library, page, flush=True)
        yield from found or []
        if not found or len(found) < 100:
            return
        time.sleep(1)


def main():
    language, libraries = sys.argv[1], sys.argv[2:]
    path = f"../data/projects_{language}.jsonl"
    done = {(r["library"], r.get("module", r["library"])) for r in map(json.loads, open(path))} if os.path.exists(path) else set()
    with open(path, "a") as out:
        for library, module in ((name.split("=")[0], name.split("=")[-1]) for name in libraries):
            if (library, module) in done:
                continue
            repositories, total = {}, 0
            for package in dependents(language, module):
                total += 1
                match = re.match(r"https?://github\.com/([\w.-]+/[\w.-]+?)(\.git)?/?$", package["repository_url"] or "")
                info = package.get("repo_metadata") or {}
                if not match or info.get("fork") or info.get("archived"):
                    continue
                pushed = info.get("pushed_at") or package["latest_release_published_at"] or ""
                if pushed[:10] < ACTIVE:
                    continue
                repositories.setdefault(match[1].lower(), {
                    "library": library, "module": module, "repository": match[1], "package": package["name"],
                    "downloads": package.get("downloads"), "stars": info.get("stargazers_count"), "pushed": pushed[:10],
                    "created": (info.get("created_at") or package["first_release_published_at"] or "")[:10]})
            for record in repositories.values():
                out.write(json.dumps(record) + "\n")
            out.flush()
            print(f"{module}: {total} dependents, {len(repositories)} active repositories", flush=True)


if __name__ == "__main__":
    main()
