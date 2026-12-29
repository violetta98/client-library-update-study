"""See whether the counted changes come back in another run (another language version, another day).

Usage: python again.py LANGUAGE FOLDER NAME     (NAME: runtime, day2)   Output: ../data/NAME_LANGUAGE.csv
"""
import collections
import csv
import glob
import json
import sys

from compare import failure_change, request_changes


def main():
    language, folder, name = sys.argv[1:4]
    cells = collections.defaultdict(list)
    for path in glob.glob(f"{folder}/{name}_{language}/*.runs.jsonl"):
        for run in map(json.loads, open(path)):
            cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    expected = collections.defaultdict(set)  # one entry per update, operation and fault
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        if row["counted"] == "yes":
            fault = "ok" if row["kind"] == "request" else row["what"].split(":")[0]
            expected[row["library"], row["old"], row["new"], row["operation"], fault].add(row["what"])
    rows, counts, updates = [], collections.Counter(), collections.defaultdict(set)
    for (library, old, new, operation, fault), names in sorted(expected.items()):
        a, b = (cells.get((library, v, operation, fault), []) for v in (old, new))
        if not a or not b:
            status = "not installed"
        elif fault == "ok":
            if not all(r["requests"] for r in a + b):
                status = "does not run"
            else:
                status = "same change" if names & {n for n, _, _ in request_changes(a, b)} else "no change"
        elif not all(r["attempts"] for r in a + b):
            status = "does not run"  # for example, an old library on a new Python
        else:
            status = "same change" if all(failure_change(x, y) for x in a for y in b) else "no change"
        rows.append([library, old, new, operation, fault, status])
        counts[status] += 1
        updates[library, old, new].add(status)
    with open(f"../data/{name}_{language}.csv", "w", newline="") as f:
        csv.writer(f).writerows([["library", "old", "new", "operation", "fault", "status"], *rows])
    both = [s for s in updates.values() if s & {"same change", "no change"}]
    print(language, dict(counts), "| updates measured", len(both), "of", len(updates), "with the change", sum("same change" in s for s in both))
    for row in rows:
        if row[-1] in ("no change", "does not run"):
            print("  ", *row)


if __name__ == "__main__":
    main()
