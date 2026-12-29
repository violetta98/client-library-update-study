"""Draw updates for the blind test of the simple check: per language 30 counted updates and 60 others, at random.

Usage: python3 plan_check.py RESULTS     (the folder that holds LANGUAGE/)
Output: ../data/check_LANGUAGE_versions.jsonl for repeat_run.py and ../data/check_sample.csv
"""
import csv
import json
import random
import sys

from summary import update
from transitions import load

CHANGED, OTHERS = 30, 60


def main():
    sample = []
    for language in ("python", "node", "java", "go"):
        _, dates = load(language, f"{sys.argv[1]}/{language}")
        changed = {update(r)[-3:] for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")) if r["counted"] == "yes"}
        every = {update(r)[-3:] for r in csv.DictReader(open(f"../data/{language}_transitions.csv"))}
        chance = random.Random(f"20261228 {language}")
        drawn = [(u, 1) for u in chance.sample(sorted(every & changed), CHANGED)]
        drawn += [(u, 0) for u in chance.sample(sorted(every - changed), OTHERS)]
        sample += [(language, *u, counted) for u, counted in drawn]
        modules = {}
        if language == "go":
            for row in map(json.loads, open("../languages/data/versions_go.jsonl")):
                modules[row["library"], row["version"]] = row["module"]
        with open(f"../data/check_{language}_versions.jsonl", "w") as f:
            for library, version in sorted({(u[0], v) for u, _ in drawn for v in u[1:]}):
                row = {"library": library, "version": version, "released": dates[library, version]}
                if modules:
                    row["module"] = modules[library, version]
                f.write(json.dumps(row) + "\n")
        print(language, len(every & changed), "counted,", len(every - changed), "others")
    with open("../data/check_sample.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(("language", "library", "old", "new", "counted"))
        table.writerows(sample)


main()
