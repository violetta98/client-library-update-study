"""Compare the two sides of each Java project by the rules of analysis/compare.py and analysis/confirm.py.

Usage: python3 java_compare.py FOLDER     (with PROJECT.old.json and PROJECT.new.json)
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "analysis"))
from compare import request_changes  # noqa: E402
from confirm import group, separated  # noqa: E402

for row in csv.DictReader(open(HERE / "java_choices.csv")):
    name = row["repository"].split("/")[1].lower()
    files = [Path(sys.argv[1]) / f"{name}.{side}.json" for side in ("old", "new")]
    if not all(f.exists() for f in files):
        continue
    sides = [json.loads(f.read_text()) for f in files]
    print(f"\n== {row['repository']}  {row['library']} {row['old']} -> {row['new']}")
    for runs, side in zip(sides, ("old", "new")):
        for run in runs:
            run.update(version=row[side], block_s=run["seconds"])
    for fault in dict.fromkeys(r["fault"] for r in sides[0]):
        old, new = ([r for r in runs if r["fault"] == fault] for runs in sides)
        for label, runs in (("old", old), ("new", new)):
            print(f"  {fault:10} {label} attempts {[r['attempts'] for r in runs]} seconds {[r['seconds'] for r in runs]} exit {sorted({str(r['code']) for r in runs})}")
        if fault != "ok":
            print("             ->", separated(old, new) or "no change")
        else:
            for field, before, after in request_changes(old, new):
                print("             request:", field, "|", before[:120], "=>", after[:120], "|", group(field, before, after))
