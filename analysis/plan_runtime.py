"""Plan one more run of every confirmed change on another version of Python, Node.js, Java or Go.

Usage: python plan_runtime.py LANGUAGE     Output: ../data/runtime_LANGUAGE_{versions,cells}.jsonl
"""
import csv
import glob
import json
import sys


def main():
    language = sys.argv[1]
    cells = set()
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        if row["counted"] == "yes":
            fault = "ok" if row["kind"] == "request" else row["what"].split(":")[0]
            cells |= {(row["library"], version, row["operation"], fault) for version in (row["old"], row["new"])}
    planned = {}
    for path in sorted(glob.glob(f"../data/repeat*_{language}_versions.jsonl")):
        for v in map(json.loads, open(path)):
            planned[v["library"], v["version"]] = v
    wanted = sorted({cell[:2] for cell in cells})
    print(language, len(wanted), "versions", len(cells), "cells; without a plan:", [w for w in wanted if w not in planned][:5])
    with open(f"../data/runtime_{language}_versions.jsonl", "w") as out:
        out.writelines(json.dumps({k: v for k, v in planned[w].items() if k != "python"}) + "\n" for w in wanted if w in planned)
    with open(f"../data/runtime_{language}_cells.jsonl", "w") as out:
        out.writelines(json.dumps(dict(zip(("library", "version", "operation", "fault"), c))) + "\n" for c in sorted(cells) if c[:2] in planned)


if __name__ == "__main__":
    main()
