"""Does a change come from the library itself or from another package that was installed with it?

The last old release was measured again with the other packages as they were at the date of the changed release.
If it still behaves as before, the library itself changed; if it behaves like the new release, another package did.
Usage: python origin.py LANGUAGE FOLDER     Output: ../data/origin_LANGUAGE.csv
"""
import collections
import csv
import sys

from confirm import separated
from explicit import load


def main():
    language, folder = sys.argv[1:]
    crossed = load(f"{folder}/origin_{language}/*.runs.jsonl")
    normal = load(f"{folder}/repeat*_{language}/*.runs.jsonl")
    for key, runs in load(f"{folder}/bisect*_{language}/*.runs.jsonl").items():
        normal[key] += runs
    rows, count = [], collections.Counter()
    for row in csv.DictReader(open(f"../data/{language}_exact.csv")):
        if row["still_open"] != "0" or row["fault"] == "ok":
            continue

        def runs(source, *versions):
            return next((source[k] for v in versions if source.get(k := (row["library"], v, row["operation"], row["fault"]))), None)
        old, new, mixed = runs(normal, row["last_old"], row["old"]), runs(normal, row["first_new"], row["new"]), runs(crossed, row["last_old"])
        if not (old and new and mixed):
            origin = "not measured"
        else:
            like_old, like_new = not separated(old, mixed), not separated(mixed, new)
            origin = "library" if like_old and not like_new else "other package" if like_new and not like_old else "unclear"
        count[origin] += 1
        rows.append([row[k] for k in ("library", "last_old", "first_new", "operation", "fault")] + [origin])
    with open(f"../data/origin_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["library", "last_old", "first_new", "operation", "fault", "origin"], *rows])
    print(language, dict(count))


if __name__ == "__main__":
    main()
