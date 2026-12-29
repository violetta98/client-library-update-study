"""Does the comparison of tool/contract.py show the update in the projects' own calls? Fresh runs, made as step 3 of protocol/BUILD_TEST.md.

The project is unchanged: `record` with the old release, `check --limit 90` with the new one, all five faults.
The seven Python projects were repeated with the corrected tool, as in build_summary.py; the first runs give the same answers.
Usage: python project_check.py [PAPER_FOLDER]     Input: ../projects/cases/build/*_results.csv, ../data/own_code.csv
Output: ../data/project_check.csv; numbers_check.tex in the paper folder
"""
import csv
import sys
from pathlib import Path


def main():
    with open("../data/own_code.csv") as file:
        own = {r["repository"]: r for r in csv.DictReader(file)}
    rows = []
    for language in ("python", "node", "java", "go"):
        with open(f"../projects/cases/build/{language}_results{'_tool2' if language == 'python' else ''}.csv") as file:
            for r in csv.DictReader(file):
                known = own.get(r["repository"])
                if known is None:  # the library is excluded
                    continue
                found = not r["check_unpatched"].lower().startswith("no difference")
                rows.append({"language": language, "repository": r["repository"], "library": r["library"], "RQ3": known["outcome"], "part": known["part"],
                             "comparison": "differs" if found else "no difference"})
    with open("../data/project_check.csv", "w", newline="") as file:
        table = csv.DictWriter(file, rows[0])
        table.writeheader()
        table.writerows(rows)
    changed = [r for r in rows if r["RQ3"] == "changed"]
    failure = [r for r in changed if r["part"] in ("failure", "both")]
    same = [r for r in rows if r["RQ3"] == "same"]
    count = lambda part: sum(r["comparison"] == "differs" for r in part)
    numbers = {"nFresh": count(changed), "nFreshOf": len(changed), "nFreshFailure": count(failure), "nFreshFailureOf": len(failure), "nFreshFalse": count(same), "nFreshFalseOf": len(same)}
    print(numbers, "missed:", [r["repository"] for r in changed if r["comparison"] != "differs"])
    if len(sys.argv) > 1:
        Path(sys.argv[1], "numbers_check.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))


if __name__ == "__main__":
    main()
