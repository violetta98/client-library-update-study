"""The 14 pairs of the pilot: does the project's own call change, and do its tests notice?

Usage: python pilot_summary.py FOLDER     (output of projects/pilot/run_all.sh)     Output: ../data/pilot_pairs.csv
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "../projects/pilot")
from pairs import PAIRS, UPDATES


def tests(folder, name):
    path = folder / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else None


def calls(folder, name):
    """The different observations of the five calls."""
    return {json.dumps(clean(json.loads(line)), sort_keys=True) for line in open(folder / f"{name}.calls")}


def clean(call):
    """A random boundary between the parts of a body or the port of our server is not a change."""
    for request in call.get("requests", []):
        kind = request["headers"].get("content-type", "")
        if "boundary=" in kind:
            request["headers"]["content-type"], request["body"] = kind.split("boundary=")[0], "(parts)"
            request["headers"].pop("content-length", None)
        request["body"] = re.sub(r"(127\.0\.0\.1%3A)\d+", r"\1PORT", request["body"])
    return call


def main():
    folder, rows = Path(sys.argv[1]), []
    for name, (update, repository, tag, *_) in PAIRS.items():
        runs = {side: [tests(folder, f"{name}.{side}.{i}") for i in (1, 2, 3)] for side in ("old", "new")}
        broken = tests(folder, f"{name}.old.broken")
        if None in [*runs["old"], *runs["new"]]:
            print(name, "is not complete")
            continue
        passed = {side: [{t for t, s in run["results"].items() if s == "passed"} for run in runs[side]] for side in runs}
        stable = set.intersection(*passed["old"])
        calling = stable & set(runs["old"][0]["calling"])
        old, new = calls(folder, f"{name}.old"), calls(folder, f"{name}.new")
        rows.append({"project": name, "repository": repository, "tag": tag, "old": " ".join(UPDATES[update][0]), "new": " ".join(UPDATES[update][1]),
                     "tests": len(stable), "tests that call the library": len(calling),
                     "fail with a broken library": len(stable - {t for t, s in broken["results"].items() if s == "passed"}) if broken else "run does not end",
                     "fail after the update": len(stable - set.union(*passed["new"])),
                     "call changed": "yes" if not old & new else "no" if old == new else "unclear",
                     "before": min(old)[:600], "after": min(new)[:600]})
    with open("../data/pilot_pairs.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(*[r[k] for k in ("project", "tests", "tests that call the library", "fail with a broken library", "fail after the update", "call changed")])


if __name__ == "__main__":
    main()
