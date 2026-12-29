"""Compare the behaviour under faults against a real server with the behaviour against our test server.

Usage: python real/compare.py LANGUAGE FOLDER     (the folder with real/ and data/)
"""
import collections
import csv
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
from compare import failure_change


def load(patterns):
    cells = collections.defaultdict(list)
    for pattern in patterns:
        for path in glob.glob(pattern):
            for run in map(json.loads, open(path)):
                cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    return cells


def main():
    language, folder = sys.argv[1:]
    ours = load([f"{folder}/data/{name}_{language}/*.runs.jsonl" for name in ("repeat*", "bisect*")] +
                [f"{folder}/{p}/*.runs.jsonl" for p in ("data/batches", "data/pilot_batches", f"languages/data/batches_{language}")])
    count, rows = collections.Counter(), []
    for key, runs in sorted(load([f"{folder}/real/real*/*.runs.jsonl"]).items()):
        if key[3] == "ok":
            continue
        before = ours.get(key)
        same = before and any(not failure_change(a, b) for a in before for b in runs)
        status = "no run with our server" if not before else "same" if same else "different"
        count[status] += 1
        rows.append([*key, status])
        if before and not same:
            print("  ", *key, "| ours", [(r["attempts"], r["block_s"]) for r in before][:3], "| real", [(r["attempts"], r["block_s"]) for r in runs])
    with open(f"{Path(__file__).parent.parent}/data/real_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["library", "version", "operation", "fault", "status"], *rows])
    print(language, dict(count))


if __name__ == "__main__":
    main()
