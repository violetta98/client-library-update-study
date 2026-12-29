"""Show what the check sees in the changes that maintainers described (list: ../data/described.csv).

Same functions as check_test.py. The four faults of the brief are 503, silence, reset and 429; one lost reply is shown beside them.
Whether a difference is the described one was judged by reading (../data/described_judged.csv, with the proof where the call is another one).
Usage: python3 described_check.py RESULTS     (the folder that holds LANGUAGE/described/)
Output: ../data/described_result.csv and the differences in words
"""
import collections
import csv
import glob
import json
import sys

from compare import failure_change, request_changes
from confirm import group
from summary import wilson
from transitions import release

FAULTS = ("503", "stall", "reset", "429_ra", "once_reset")


def runs_of(folder, language):
    runs = collections.defaultdict(list)
    for path in sorted(glob.glob(f"{folder}/{language}/described/*.runs.jsonl")):
        for r in map(json.loads, open(path)):
            runs[r["library"], r["version"], r["operation"], r["fault"]].append(r)
    return runs


def words(run):
    return f"{run['attempts']} att., " + ("no end in 90 s" if run["censored"] else f"{run['block_s']} s") + (", error" if run["error"] else ", ok")


def compare(runs, row):
    """Return (operations measured, [(operation, fault, kind, text)])."""
    old, new = (row["library"], row["before"]), (row["library"], row["release"])
    measured, found = [], []
    for operation in ("read", "write"):
        a, b = runs[*old, operation, "ok"], runs[*new, operation, "ok"]
        if len(a) < 2 or len(b) < 2 or any(r["error"] or not r["attempts"] for r in a[:2] + b[:2]):
            continue
        measured.append(operation)
        found += [(operation, "ok", "request: " + group(*c), f"{c[0]}: {c[1][:150]} -> {c[2][:150]}") for c in request_changes(a[:2], b[:2])]
        for fault in FAULTS:
            a, b = runs[*old, operation, fault], runs[*new, operation, fault]
            if a and b:
                change = failure_change(a[0], b[0]) or (fault == "once_reset" and a[0]["attempts"] != b[0]["attempts"] and "sent again")
                if change:
                    found.append((operation, fault, change, f"{words(a[0])} -> {words(b[0])}"))
    return measured, found


def in_main_study(row):
    """Is this very release a counted change of the main study, and is it inside one of its updates?"""
    def rows(name):
        return [r for r in csv.DictReader(open(f"../data/{row['language']}_{name}.csv")) if r["library"] == row["library"]]
    counted = any(r["first_new"] == row["release"] and r["still_open"] == "0" for r in rows("exact"))
    covered = any(release(r["old"]) < release(row["release"]) <= release(r["new"]) for r in rows("transitions"))
    return int(counted), int(covered)


def main():
    judged = {r["order"]: r for r in csv.DictReader(open("../data/described_judged.csv"))}
    results = []
    for language in ("python", "node", "java", "go"):
        runs = runs_of(sys.argv[1], language)
        for row in csv.DictReader(open("../data/described.csv")):
            if row["language"] != language:
                continue
            measured, found = compare(runs, row)
            print(f"\n{row['order']} {language} {row['library']} {row['before']} -> {row['release']} [{row['kind']}] {row['claim']}\n  measured: {measured}")
            for f in found:
                print("  DIFFERENT", *f, sep=" | ")
            counted, covered = in_main_study(row)
            verdict = judged[row["order"]]
            results.append({**{k: row[k] for k in ("order", "language", "library", "before", "release", "kind", "claim")},
                            "measured": " ".join(measured), "alarms": "; ".join(sorted({f"{f[0]} {f[1]}: {f[2]}" for f in found if f[1] != "once_reset"})),
                            "alarms after one lost reply": "; ".join(sorted({f"{f[0]}: {f[2]}" for f in found if f[1] == "once_reset"})),
                            "result": verdict["result"], "reason": verdict["reason"], "proof": verdict["proof"],
                            "counted in main study": counted, "inside an update of main study": covered})
    with open("../data/described_result.csv", "w", newline="") as f:
        table = csv.DictWriter(f, results[0])
        table.writeheader()
        table.writerows(results)
    count = collections.Counter(r["result"] for r in results)
    print("\n", dict(count))
    ran = len(results) - count["could not be run"]
    for text, n in (("all that ran", ran), ("without other call or condition", ran - count["other call or condition"])):
        print(f"shown {count['shown']} of {n} ({text}): {100 * count['shown'] / n:.1f}%", [round(100 * x, 1) for x in wilson(count["shown"], n)])
    print("counted in the main study:", sum(r["counted in main study"] for r in results), "inside one of its updates:", sum(r["inside an update of main study"] for r in results))


if __name__ == "__main__":
    main()
