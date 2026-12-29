"""Stop if numbers of the paper contradict each other: sums, highlights, README, and leftovers from older runs.

Usage: python3 check_numbers.py PAPER_FOLDER
"""
import csv
import glob
import re
import sys
from pathlib import Path

paper = Path(sys.argv[1])
NUMBERS = {}
for path in sorted(glob.glob(f"{paper}/numbers*.tex")):
    for name, value in re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", open(path).read()):
        assert NUMBERS.get(name, value) == value, f"{name} has two values"
        NUMBERS[name] = value


def n(name):
    return int(NUMBERS[name].replace(",", ""))


problems = []


def same(text, a, b):
    if a != b:
        problems.append(f"{text}: {a} is not {b}")


updates = {(language, r["library"], r["old"], r["new"]) for language in ("python", "node", "java", "go")
           for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")) if r["counted"] == "yes"}
same("changed updates", n("nChanged"), len(updates))
same("changed = request + failure only", n("nChanged"), n("nRequest") + n("nOnlyFailure"))
same("shown by the requests", n("nShowRequests"), n("nRequest"))
same("levels, changed", n("nLevelMajor") + n("nLevelMinor") + n("nLevelZero"), n("nChanged"))
same("levels, all", n("nLevelMajorOf") + n("nLevelMinorOf") + n("nLevelZeroOf"), n("nUpdates"))
same("of all changed", n("nShowMajorOf"), n("nChanged"))
same("own calls", n("nOwnAll"), n("nOwnChangedOf") + n("nOwnUnreached") + n("nOwnBroken"))
same("undone", n("nUndoneOf"), n("nFailure"))
same("projects", n("nNoticedOf"), n("nProjects"))
same("release-note cases", n("nCaseClear") + n("nCaseHint") + n("nCaseNone"), n("nCaseClearOf"))

text = open(paper / "main.tex").read() if (paper / "main.tex").exists() else ""   # the text is not in the repository
used = set(re.findall(r"\\(n[A-Z]\w*)", text))
problems += [f"\\{name} is used but not defined" for name in sorted(used - set(NUMBERS))]
values = {v.replace("--", "-") for v in NUMBERS.values()}
for name in filter(Path.exists, (paper / "highlights.txt", Path("../README.md"))):
    for value in re.findall(r"\d[\d,.]*\d", open(name).read()):
        if ("," in value or name.name == "highlights.txt") and value not in values:
            problems.append(f"{name.name}: {value} is not a number of the paper")
print("\n".join(problems) or "All sums agree.")
sys.exit(bool(problems))
