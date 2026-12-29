"""Do an explicit time limit and number of retries help? Every library whose behaviour under failure changed, one update of each.

Usage: python explicit.py RESULTS [PAPER_FOLDER]     (RESULTS holds LANGUAGE/data with explicit*_LANGUAGE/ and the repeats)
Output: ../data/explicit.csv, one row per library, operation and fault; numbers_explicit.tex in the paper folder
Runs: default settings; limit 5 s and two retries (first and second round); limit 5 s and no retries.
"""
import collections
import csv
import glob
import json
import random
import statistics
import sys
from pathlib import Path

from confirm import separated
from summary import wilson
from transitions import excluded

FAULTS = ("503", "429_ra", "reset", "stall", "once_reset")
SIDES = ("old", "new")


def load(*patterns):
    cells = collections.defaultdict(list)
    for pattern in patterns:
        for path in glob.glob(pattern):
            for run in map(json.loads, open(path)):
                cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    return cells


def short(runs):
    waits = [r["block_s"] for r in runs if r["block_s"] is not None]
    return f"{statistics.median(r['attempts'] for r in runs):g} / " + (f"{statistics.median(waits):.1f} s" if waits else "cut off") if runs else ""


def bounded(sides, attempts):
    """In every run of both versions the call ends within 30 s and this number of attempts."""
    return all(r["attempts"] <= attempts and r["block_s"] is not None and r["block_s"] <= 30 for runs in sides for r in runs)


def rows_of(language, folder):
    default = load(f"{folder}/repeat*_{language}/*.runs.jsonl", f"{folder}/bisect*_{language}/*.runs.jsonl")
    two = load(f"{folder}/explicit_{language}/*.runs.jsonl", f"{folder}/explicit2_{language}/*.runs.jsonl")
    none = load(f"{folder}/explicit0_{language}/*.runs.jsonl")
    with open(f"../data/explicit_{language}_notes.csv") as file:
        notes = {r["library"]: r for r in csv.DictReader(file)}
    # Changes that appear only with our short error body are not used, as in the main results.
    with open(f"../data/{language}_confirmed.csv") as file:
        short_body = {(r["library"], r["operation"], r["what"].split(":")[0]) for r in csv.DictReader(file) if r["status"] == "only with a short error body"}
    versions = {}
    for cell in map(json.loads, open(f"../data/explicit0_{language}_cells.jsonl")):
        pair = versions.setdefault((cell["library"], cell["operation"]), [])
        if cell["version"] not in pair:
            pair.append(cell["version"])
    for (library, operation), pair in versions.items():
        if library in excluded(language):
            continue
        for fault in FAULTS:
            if (library, operation, fault) in short_body:
                continue
            runs = [[cells.get((library, v, operation, fault), []) for v in pair] for cells in (default, two, none)]
            row = {"language": language, "library": library, "old": pair[0], "new": pair[1], "operation": operation, "fault": fault}
            for name, sides, attempts in (("default", runs[0], 3), ("two retries", runs[1], 3), ("no retries", runs[2], 3)):
                row.update({f"{name} {side}": short(s) for side, s in zip(SIDES, sides)})
                measured = all(sides)
                # With default settings only the faults that showed a change were repeated on these two versions.
                row[f"{name} differs"] = separated(*sides) if measured else "" if name == "default" else "not measured"
                row[f"{name} bounded"] = int(bounded(sides, attempts)) if measured else ""
                row[f"{name} works"] = int(all(not r["error"] for r in sides[1])) if measured else ""  # the new version, in every run
            yield row | {f"offers {k}": notes[library][k] for k in ("limit", "retries", "zero")}


def by_library(part, good, times=10000):
    """95% interval when whole libraries are drawn again: the faults of one library are not independent."""
    groups = collections.defaultdict(list)
    for r in part:
        groups[r["language"], r["library"]].append(good(r))
    sums, draw = [(sum(g), len(g)) for g in groups.values()], random.Random(20261229)
    shares = sorted(sum(k for k, _ in sample) / sum(n for _, n in sample) for sample in (draw.choices(sums, k=len(sums)) for _ in range(times)))
    return f"{100 * shares[int(0.025 * times)]:.0f}--{100 * shares[int(0.975 * times)]:.0f}"


def main():
    rows = [r for language in ("python", "node", "java", "go") if Path(f"../data/explicit0_{language}_cells.jsonl").exists()
            for r in rows_of(language, f"{sys.argv[1]}/{language}/data")]
    with open("../data/explicit.csv", "w", newline="") as file:
        table = csv.DictWriter(file, rows[0])
        table.writeheader()
        table.writerows(rows)
    missing = [r for r in rows if "not measured" in (r["two retries differs"], r["no retries differs"])]
    print(len(rows), "cells,", len(missing), "not measured:", sorted({(r["language"], r["library"]) for r in missing}))
    numbers = {}

    def count(name, k, n):
        low, high = wilson(k, n)
        print(f"  {name}: {k} of {n}, {100 * k / n:.0f}% ({100 * low:.0f}-{100 * high:.0f})")
        numbers.update({f"nSet{name}": k, f"nSet{name}Of": n, f"nSet{name}Pct": f"{100 * k / n:.0f}", f"nSet{name}CI": f"{100 * low:.0f}--{100 * high:.0f}"})

    changed = [r for r in rows if r["default differs"] and r not in missing]
    full = [r for r in changed if all(r[f"offers {k}"] == "yes" for k in ("limit", "retries", "zero"))]
    numbers["nSetLibraries"] = len({(r["language"], r["library"]) for r in changed})
    for title, part, end in (("all", changed, ""), ("both options and zero in both versions", full, "Full"), ("silence", [r for r in changed if r["fault"] == "stall"], "Silence"),
                             ("other faults", [r for r in changed if r["fault"] != "stall"], "Other")):
        print(title, len({(r["language"], r["library"]) for r in part}), "libraries")
        count("DefaultBounded" + end, sum(r["default bounded"] for r in part), len(part))
        for name, key in (("Two", "two retries"), ("None", "no retries")):
            count(name + "Gone" + end, sum(not r[key + " differs"] for r in part), len(part))
            count(name + "Bounded" + end, sum(r[key + " bounded"] for r in part), len(part))
    for name, key in (("Two", "two retries"), ("None", "no retries")):
        numbers[f"nSet{name}GoneCI"] = by_library(changed, lambda r: not r[key + " differs"])
    lost = [r for r in rows if r["fault"] == "once_reset" and r not in missing]
    for name, key in (("Two", "two retries"), ("None", "no retries")):  # the price: does the call survive one lost connection?
        count(name + "Survives", sum(r[key + " works"] for r in lost), len(lost))
    calm = [r for r in rows if not r["default differs"] and r not in missing]
    print("no difference by default:", len(calm), "| new difference with two retries", sum(bool(r["two retries differs"]) for r in calm), "| with none", sum(bool(r["no retries differs"]) for r in calm))
    libraries = {(r["language"], r["library"]): r for r in rows}.values()
    for key, name in (("limit", "Limit"), ("retries", "Retries"), ("zero", "Zero")):
        count("Offers" + name, sum(r[f"offers {key}"] == "yes" for r in libraries), len(libraries))
    if len(sys.argv) > 2:
        Path(sys.argv[2], "numbers_explicit.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))


if __name__ == "__main__":
    main()
