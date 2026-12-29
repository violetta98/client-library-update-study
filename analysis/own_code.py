"""Join the results of the projects' own code (projects/cases/own) with the tests of the same projects.

Usage: python own_code.py     Input: ../projects/cases/own/*_results.csv, ../data/pairs.csv     Output: ../data/own_code.csv
"""
import collections
import csv

FIELDS = ["language", "repository", "library", "old", "new", "outcome", "part", "tests", "noticed", "call", "what changed", "notes"]


def main():
    with open("../data/pairs.csv") as file:
        pairs = {(r["repository"], r["library"], r["old"]): r for r in csv.DictReader(file)}
    rows = []
    for language in ("python", "node", "java", "go"):
        with open(f"../projects/cases/own/{language}_results.csv") as file:
            for r in csv.DictReader(file):
                pair = pairs.get((r["repository"], r["library"], r["old"]))
                if pair is None:  # the library is excluded
                    continue
                if pair["status"] not in ("tested", "same repository under an old name"):
                    r["outcome"], r["part"] = "left out", ""  # the project is archived or does not allow this update
                rows.append({**{k: r[k] for k in FIELDS if k in r}, "tests": pair["stable"], "noticed": pair["noticed"]})
    with open("../data/own_code.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    for language in ("python", "node", "java", "go"):
        print(language, dict(collections.Counter(r["outcome"] for r in rows if r["language"] == language)))
    changed = [r for r in rows if r["outcome"] == "changed"]
    print(len(changed), "changed:", dict(collections.Counter(r["part"] for r in changed)), "| tests noticed:", sum(int(r["noticed"]) > 0 for r in changed))


if __name__ == "__main__":
    main()
