"""Copy the runs behind the examples in cases.csv: for each version the one with the middle duration.

Usage: python pick_cases.py RESULTS_FOLDER      (the folder with python/, node/, java/, go/)
"""
import csv
import glob
import json
import sys

with open("cases.csv") as f, open("cases.jsonl", "w") as out:
    for case in csv.DictReader(f):
        for side in ("old", "new"):
            runs = [r for p in glob.glob(f"{sys.argv[1]}/{case['language']}/data/repeat*_{case['language']}/*.runs.jsonl") for r in map(json.loads, open(p))
                    if all(r[k] == case[k] for k in ("library", "operation", "fault")) and r["version"] == case[side]]
            runs.sort(key=lambda r: r["block_s"] or 660)
            run = runs[len(runs) // 2]
            out.write(json.dumps({k: run[k] for k in ("library", "version", "operation", "fault", "attempts", "gaps", "block_s", "censored", "error")}) + "\n")
