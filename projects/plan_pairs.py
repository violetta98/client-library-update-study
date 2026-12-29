"""List the project-update pairs to try: for each confirmed change, its candidate projects in random order.

The update is the narrow one: from the last release with the old behaviour to the first release with the new one.

Usage: python3 plan_pairs.py LANGUAGE
Input: ../data/LANGUAGE_exact.csv, ../data/projects_LANGUAGE.jsonl. Output: ../data/pairs_LANGUAGE.jsonl
"""
import collections
import csv
import json
import random
import sys

MIN_STARS, TRIES = 20, 60


def module_of(language, library, version):
    """Go: from major version 2 on, the module name ends with /v2, /v3 ..."""
    major = version.lstrip("v").split(".")[0]
    if language != "go" or library.endswith("/v" + major) or major in "01" or "+incompatible" in version:
        return library
    return f"{library}/v{major}"


def main():
    language = sys.argv[1]
    updates = {}
    for row in csv.DictReader(open(f"../data/{language}_exact.csv")):
        if row["still_open"] == "0":
            updates[row["library"], row["last_old"], row["first_new"]] = row["date"]
    projects = collections.defaultdict(list)
    for project in map(json.loads, open(f"../data/projects_{language}.jsonl")):
        if (project["stars"] or 0) >= MIN_STARS:
            projects[project["library"]].append(project)
    order = random.Random(20261227)
    jobs = []
    for (library, old, new), date in sorted(updates.items()):
        module = module_of(language, library, old)
        if module != module_of(language, library, new):
            continue  # the new version has another name in Go, so nobody gets it without changing the code
        fitting = sorted((p for p in projects[library] if p["created"] < date and p.get("module", library) == module), key=lambda p: p["repository"])
        for project in order.sample(fitting, min(TRIES, len(fitting))):
            jobs.append({"language": language, "library": library, "module": module, "old": old, "new": new, "date": date,
                         "repository": project["repository"], "stars": project["stars"], "downloads": project["downloads"]})
    # The updates of one library take turns, so that the limit per library is shared between them.
    turns = collections.Counter()
    for job in jobs:
        turns[job["library"], job["new"]] += 1
        job["turn"] = turns[job["library"], job["new"]]
    jobs.sort(key=lambda j: (j["library"], j["turn"], j["new"]))
    with open(f"../data/pairs_{language}.jsonl", "w") as out:
        out.writelines(json.dumps(job) + "\n" for job in jobs)
    print(language, len(updates), "updates,", len(jobs), "possible pairs")


if __name__ == "__main__":
    main()
