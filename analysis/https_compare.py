"""Does the verdict on an update change if the server speaks HTTPS? Same sample updates, HTTP run against HTTPS run.

Usage: python3 https_compare.py RESULTS     Output: ../data/https_check.csv
"""
import collections
import csv
import glob
import json
import sys

from compare import failure_change, request_changes
from confirm import group

FAULTS = ("503", "429_ra", "reset", "stall", "once_reset")


def load(folder):
    runs = collections.defaultdict(list)
    for path in glob.glob(f"{folder}/*.runs.jsonl"):
        for r in map(json.loads, open(path)):
            runs[r["library"], r["version"], r["operation"], r["fault"]].append(r)
    return runs


def works(runs):
    return len(runs) > 1 and all(r["attempts"] and not r["error"] for r in runs[:2])


def differs(a, b):
    return bool(a and b and (failure_change(a[0], b[0]) or a[0]["fault"] == "once_reset" and a[0]["attempts"] != b[0]["attempts"]))


def main():
    rows = []
    for u in csv.DictReader(open("../data/https_sample.csv")):
        plain, secure = (load(f"{sys.argv[1]}/{u['language']}/data/{name}_{u['language']}") for name in ("check", "https"))
        found = {"http": set(), "https": set()}
        ran, other = 0, set()
        for operation in ("read", "write"):
            sides = [[runs.get((u["library"], u[side], operation, "ok"), []) for side in ("old", "new")] for runs in (plain, secure)]
            if not all(works(s) for s in sides[0]) or not all(works(s) for s in sides[1]):
                continue
            ran += 1
            for name, runs, (a, b) in (("http", plain, sides[0]), ("https", secure, sides[1])):
                found[name] |= {f"{operation} request: " + group(*c) for c in request_changes(a[:2], b[:2])}
                for fault in FAULTS:
                    if differs(*(runs.get((u["library"], u[side], operation, fault), []) for side in ("old", "new"))):
                        found[name].add(f"{operation} {fault}")
            for side in ("old", "new"):  # one version, HTTP against HTTPS
                other |= {f"{side} {operation} {fault}" for fault in FAULTS if differs(plain.get((u["library"], u[side], operation, fault), []), secure.get((u["library"], u[side], operation, fault), []))}
        rows.append({**u, "calls compared": ran, "http": "; ".join(sorted(found["http"])), "https": "; ".join(sorted(found["https"])),
                     "same verdict": int(bool(found["http"]) == bool(found["https"])) if ran else "", "version behaves differently": "; ".join(sorted(other))})
    with open("../data/https_check.csv", "w", newline="") as file:
        table = csv.DictWriter(file, rows[0])
        table.writeheader()
        table.writerows(rows)
    compared = [r for r in rows if r["calls compared"]]
    print(len(rows), "updates,", len(compared), "compared, same verdict", sum(r["same verdict"] for r in compared),
          "| same list of differences", sum(r["http"] == r["https"] for r in compared), "| a version behaves differently", sum(bool(r["version behaves differently"]) for r in compared))
    for r in compared:
        if r["http"] != r["https"] or r["version behaves differently"]:
            print(r["language"], r["library"], r["old"], r["new"], "| http:", r["http"], "| https:", r["https"], "|", r["version behaves differently"])


if __name__ == "__main__":
    main()
