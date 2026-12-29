"""Score the blind test of the simple check (plan_check.py): how many changes does one short run show, and how often is it wrong?

Usage: python3 check_test.py RESULTS     Output: ../data/check_test.csv
"""
import collections
import csv
import glob
import json
import sys

from compare import failure_change, request_changes
from confirm import group
from summary import wilson
from transitions import excluded

FEW = ("503", "stall", "once_reset")


def main():
    rows = []
    for language in ("python", "node", "java", "go"):
        runs = collections.defaultdict(list)
        for path in glob.glob(f"{sys.argv[1]}/{language}/data/check_{language}/*.runs.jsonl"):
            for r in map(json.loads, open(path)):
                runs[r["library"], r["version"], r["operation"], r["fault"]].append(r)
        operations = collections.defaultdict(set)
        for library, version, operation, _ in runs:
            operations[library, version].add(operation)
        known, kinds = set(), collections.defaultdict(set)
        for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
            known.add((r["library"], r["old"], r["new"]))
            if r["counted"] == "yes":
                kinds[r["library"], r["old"], r["new"]].add(r["kind"])
        for u in csv.DictReader(open("../data/check_sample.csv")):
            if u["language"] != language or u["library"] in excluded(language):
                continue
            old, new = (u["library"], u["old"]), (u["library"], u["new"])
            alarms, compared = set(), 0
            for operation in operations[old] & operations[new]:
                a, b = runs[*old, operation, "ok"], runs[*new, operation, "ok"]
                if len(a) < 2 or len(b) < 2 or any(r["error"] or not r["attempts"] for r in a[:2] + b[:2]):
                    continue
                compared += 1
                alarms |= {"request: " + group(*change) for change in request_changes(a[:2], b[:2])}
                for fault in FEW:
                    a, b = runs[*old, operation, fault], runs[*new, operation, fault]
                    if a and b and (failure_change(a[0], b[0]) or fault == "once_reset" and a[0]["attempts"] != b[0]["attempts"]):
                        alarms.add("failure: " + fault)
            # A known change counts as found only if the alarm is of the same kind: the request or the behaviour under failure.
            seen = {"request" for a in alarms if a == "request: substantive"} | {"failure" for a in alarms if a.startswith("failure")}
            found = bool(seen & kinds[u["library"], u["old"], u["new"]])
            rows.append({**u, "measured": int(compared > 0), "recorded before": int((u["library"], u["old"], u["new"]) in known),
                         "known change found": int(found), "alarms": "; ".join(sorted(alarms))})
    with open("../data/check_test.csv", "w", newline="") as f:
        table = csv.DictWriter(f, rows[0])
        table.writeheader()
        table.writerows(rows)
    for language in ("python", "node", "java", "go", "all"):
        part = [r for r in rows if r["measured"] and language in (r["language"], "all")]
        counted, others = [r for r in part if r["counted"] == "1"], [r for r in part if r["counted"] == "0"]
        shown, alarm = sum(r["known change found"] for r in counted), [r for r in others if r["alarms"]]
        if counted and others:
            print(language, f"shown {shown} of {len(counted)}", [round(100 * x) for x in wilson(shown, len(counted))],
                  f"| alarm without a counted change {len(alarm)} of {len(others)}", [round(100 * x, 1) for x in wilson(len(alarm), len(others))],
                  "| of these not recorded before", sum(not r["recorded before"] for r in alarm))
    print("not measured again:", sum(not r["measured"] for r in rows), "of", len(rows))


main()
