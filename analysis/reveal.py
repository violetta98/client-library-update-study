"""Which simple check would have shown each counted update before it was merged?

Usage: python reveal.py RESULTS     (the folder that holds LANGUAGE/data/)
Output: ../data/reveal.csv (one row per counted update) and a table on the screen.
Checks: a comparison of the requests of a successful call; a test with a failing service that gives up after 5, 30 or 90 s;
the same test with the three faults that are easiest to set up, and with 429 as the fourth; a careful look at major versions only.
"""
import collections
import csv
import glob
import json
import sys

LIMITS = (5, 30, 90)
FEW = {"503", "stall", "once_reset"}


def seen_within(run, limit):
    """What a test that waits this long can tell: the number of requests, whether the call is over, and how."""
    spent, attempts = 0, 1
    for gap in run["gaps"]:
        spent += gap
        attempts += spent <= limit
    over = not run["censored"] and run["block_s"] is not None and run["block_s"] <= limit
    return attempts, over, bool(run["error"]) if over else None


def differs(old, new, limit):
    a, b = {seen_within(r, limit) for r in old}, {seen_within(r, limit) for r in new}
    return bool(old and new) and not a & b


def main():
    rows = []
    for language in ("python", "node", "java", "go"):
        cells = collections.defaultdict(list)
        for path in glob.glob(f"{sys.argv[1]}/{language}/data/repeat*_{language}/*.runs.jsonl"):
            for run in map(json.loads, open(path)):
                if run["fault"] != "ok":
                    run.pop("requests", None)
                    cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
        updates = collections.defaultdict(list)
        for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
            if r["counted"] == "yes":
                updates[r["library"], r["old"], r["new"], r["level"]].append(r)
        for (library, old, new, level), changes in updates.items():
            faults = {(r["operation"], r["what"].split(":")[0]) for r in changes if r["kind"] == "failure"}
            row = {"language": language, "library": library, "old": old, "new": new, "level": level,
                   "request": int(any(r["kind"] == "request" for r in changes)), "failure": int(bool(faults))}
            for limit in LIMITS:
                shown = {f for op, f in faults if differs(cells[library, old, op, f], cells[library, new, op, f], limit)}
                row[f"faults {limit} s"] = int(bool(shown))
                row[f"three faults {limit} s"] = int(bool(shown & FEW))
                row[f"four faults {limit} s"] = int(bool(shown & (FEW | {"429_ra"})))
            rows.append(row)
    with open("../data/reveal.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    n, failure = len(rows), sum(r["failure"] for r in rows)
    print(n, "updates,", failure, "with a change under failures,", sum(r["failure"] and not r["request"] for r in rows), "only there")
    checks = {"compare requests": lambda r: r["request"], "major versions only": lambda r: r["level"] == "major" and not r["old"].lstrip("v").startswith("0."),
              **{name: (lambda r, name=name: r[name]) for name in rows[0] if " s" in name and "fault" in name},
              "requests + three faults 30 s": lambda r: r["request"] or r["three faults 30 s"],
              "requests + three faults 90 s": lambda r: r["request"] or r["three faults 90 s"]}
    for name, check in checks.items():
        print(f"{name:32} shows {sum(bool(check(r)) for r in rows):4} of {n} updates, {sum(bool(check(r)) and r['failure'] for r in rows):4} of {failure} with a change under failures")


if __name__ == "__main__":
    main()
