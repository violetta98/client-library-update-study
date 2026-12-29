"""List the cells that must be repeated: both sides of every difference found in the main run.

Usage: python plan_repeats.py LANGUAGE [folder with the results]
Output: ../data/repeat_LANGUAGE_versions.jsonl and ../data/repeat_LANGUAGE_cells.jsonl
"""
import csv
import json
import sys

from transitions import load


def main():
    language, root = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".."
    _, dates = load(language, root)
    cells = set()
    for row in csv.DictReader(open(f"../data/{language}_changes.csv")):
        fault = "ok" if row["kind"] == "request" else row["what"].split(":")[0]
        for version in (row["old"], row["new"]):
            cells.add((row["library"], version, row["operation"], fault))
    versions = sorted({cell[:2] for cell in cells})
    modules = {}
    if language == "go":
        for line in open("../languages/data/versions_go.jsonl"):
            row = json.loads(line)
            modules[row["library"], row["version"]] = row["module"]
    with open(f"../data/repeat_{language}_versions.jsonl", "w") as out:
        for library, version in versions:
            row = {"library": library, "version": version, "released": dates[library, version]}
            if modules:
                row["module"] = modules[library, version]
            out.write(json.dumps(row) + "\n")
    with open(f"../data/repeat_{language}_cells.jsonl", "w") as out:
        for cell in sorted(cells):
            out.write(json.dumps(dict(zip(("library", "version", "operation", "fault"), cell))) + "\n")
    print(language, len(versions), "versions,", len(cells), "cells")


if __name__ == "__main__":
    main()
