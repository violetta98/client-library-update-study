"""Do the release notes belong to the right package? The tag that we read must be as old as the published package.

A repository with several packages can hold the same version number twice. Then the tag of the other package has another date.
Usage: python check_tags.py     Input: ../data/notes_LANGUAGE.jsonl, LANGUAGE_exact.csv, the copies in /tmp/notes_repos
Output: ../data/tag_dates.csv
"""
import csv
import datetime
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPOS = Path("/tmp/notes_repos")


def tag_date(item):
    note, released = item
    repo = REPOS / re.sub(r"\W+", "_", note["repository"])
    found = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%cs", note["tag_to"]], capture_output=True, text=True).stdout.strip()
    days = (datetime.date.fromisoformat(released) - datetime.date.fromisoformat(found)).days if found else ""
    return [note["language"], note["library"], note["new"], note["repository"], note["tag_to"], released, found, days]


def main():
    items = []
    for language in ("python", "node", "java", "go"):
        with open(f"../data/{language}_exact.csv") as file:
            dates = {(r["library"], r["first_new"]): r["date"] for r in csv.DictReader(file)}
        for note in map(json.loads, open(f"../data/notes_{language}.jsonl")):
            if note["kind"] == "change" and note.get("tag_to") and (note["library"], note["new"]) in dates:
                items.append(({**note, "language": language}, dates[note["library"], note["new"]]))
    with ThreadPoolExecutor(6) as pool:
        rows = sorted(pool.map(tag_date, items), key=lambda r: -abs(r[-1] or 0))
    with open("../data/tag_dates.csv", "w", newline="") as file:
        csv.writer(file).writerows([["language", "library", "version", "repository", "tag", "package published", "tag date", "days between"], *rows])
    far = [r for r in rows if r[-1] == "" or abs(r[-1]) > 7]
    print(len(rows), "releases,", len(far), "with more than a week between tag and package")
    for r in far:
        print("  ", *r)


if __name__ == "__main__":
    main()
