"""Do the confirmed changes under 503 and 429 also appear with detailed error bodies?

Usage: python check_rich.py LANGUAGE FOLDER     (the folder that holds rich_LANGUAGE/)
"""
import collections
import csv
import glob
import json
import sys

from confirm import separated


def main():
    language, folder = sys.argv[1:]
    cells = collections.defaultdict(list)
    for path in glob.glob(f"{folder}/rich_{language}/*.runs.jsonl"):
        for run in map(json.loads, open(path)):
            cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    count = collections.Counter()
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        fault = row["what"].split(":")[0]
        if row["kind"] != "failure" or row["counted"] != "yes" or fault not in ("503", "429_ra"):
            continue
        old, new = (cells[row["library"], row[side], row["operation"], fault] for side in ("old", "new"))
        state = "missing" if not old or not new else "same change" if separated(old, new) else "no change now"
        count[state] += 1
        if state != "same change":
            print("  ", state, row["library"], row["old"], row["new"], row["operation"], fault, "| short body:", row["before"], "=>", row["after"],
                  "| detailed:", [r["attempts"] for r in old], "=>", [r["attempts"] for r in new])
    print(language, dict(count))


if __name__ == "__main__":
    main()
