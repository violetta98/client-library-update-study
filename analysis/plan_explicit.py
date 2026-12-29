"""Choose the updates for the test with explicit settings: one update of every library with a confirmed change under a fault.
The first round had 15 libraries per language, drawn at random.

Usage: python plan_explicit.py LANGUAGE     Input: ../data/explicit_LANGUAGE_* (first round)
Output: explicit2_LANGUAGE (one update of every other library, two retries) and explicit0_LANGUAGE (all of them, no retries).
"""
import csv
import json
import random
import sys

FAULTS = ("503", "429_ra", "reset", "stall", "once_reset")


def main():
    language = sys.argv[1]
    updates = {}
    for row in csv.DictReader(open(f"../data/{language}_exact.csv")):
        if row["fault"] != "ok" and row["still_open"] == "0":
            key = (row["last_old"], row["first_new"], row["operation"])
            updates.setdefault(row["library"], {}).setdefault(key, row)
    released = {}
    for name in (f"repeat_{language}", *(f"bisect{n}_{language}" for n in range(1, 7))):
        try:
            for v in map(json.loads, open(f"../data/{name}_versions.jsonl")):
                released[v["library"], v["version"]] = v
        except FileNotFoundError:
            pass
    drawn = {}  # the first round stays as it was drawn (seed 20261228), although some exact releases were corrected later
    for cell in map(json.loads, open(f"../data/explicit_{language}_cells.jsonl")):
        drawn.setdefault(cell["library"], [cell["operation"]]).append(cell["version"])
    drawn = {library: (v[1], v[-1], v[0]) for library, v in drawn.items()}
    for v in map(json.loads, open(f"../data/explicit_{language}_versions.jsonl")):
        released[v["library"], v["version"]] = v
    order = random.Random(20261229)
    others = {library: order.choice(sorted(updates[library])) for library in sorted(updates) if library not in drawn}
    write(f"explicit2_{language}", others, released)
    write(f"explicit0_{language}", drawn | others, released)


def write(name, drawn, released):
    versions, cells = {}, []
    for library, (old, new, operation) in drawn.items():
        print(library, old, new, operation)
        for version in (old, new):
            versions[library, version] = released[library, version]
            cells += [{"library": library, "version": version, "operation": operation, "fault": f} for f in ("ok", *FAULTS)]
    with open(f"../data/{name}_versions.jsonl", "w") as out:
        out.writelines(json.dumps(v) + "\n" for v in versions.values())
    with open(f"../data/{name}_cells.jsonl", "w") as out:
        out.writelines(json.dumps(c) + "\n" for c in cells)


if __name__ == "__main__":
    main()
