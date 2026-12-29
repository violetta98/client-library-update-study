"""Plan the check with detailed error bodies: both sides of every confirmed change under 503 or 429, three repetitions.

Usage: python plan_rich.py LANGUAGE     Output: ../data/rich_LANGUAGE_{versions,cells}.jsonl
"""
import csv
import json
import sys


def main():
    language = sys.argv[1]
    cells = set()
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        fault = row["what"].split(":")[0]
        if row["kind"] == "failure" and row["counted"] == "yes" and fault in ("503", "429_ra"):
            cells |= {(row["library"], version, row["operation"], fault) for version in (row["old"], row["new"])}
    wanted = {cell[:2] for cell in cells}
    versions = [v for v in map(json.loads, open(f"../data/repeat_{language}_versions.jsonl")) if (v["library"], v["version"]) in wanted]
    with open(f"../data/rich_{language}_versions.jsonl", "w") as out:
        out.writelines(json.dumps(v) + "\n" for v in versions)
    with open(f"../data/rich_{language}_cells.jsonl", "w") as out:
        out.writelines(json.dumps(dict(zip(("library", "version", "operation", "fault"), c))) + "\n" for c in sorted(cells))
    print(language, len(versions), "versions", len(cells), "cells")


if __name__ == "__main__":
    main()
