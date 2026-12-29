"""Make a table from the saved runs.

python3 python_results.py RESULTS python_hand.json python_results.csv     RESULTS is the folder aws_results/python/build
python3 python_results.py RESULTS2 python_hand_tool2.json python_results_tool2.csv RESULTS     build2; the project's tests ran only the first time
"""
import csv
import io
import json
import statistics
import sys
import tokenize
from pathlib import Path

from python_table import tests, text

HERE = Path(__file__).resolve().parent
RESULTS = Path(sys.argv[1])
# Set by hand: kind, limits set, missing option, quiet pair, outcome, notes
HAND = json.loads((HERE / sys.argv[2]).read_text())
TESTS = Path(sys.argv[4]) if len(sys.argv) > 4 else RESULTS


def patch_lines(path):
    """Added lines without blanks, comments and lines of documentation (a replaced line counts once)."""
    if not path.exists():
        return 0
    kept = [l[1:].strip() for l in path.read_text().splitlines() if l.startswith("+") and not l.startswith("+++")]
    return sum(bool(l) and not l.startswith(("#", ":param")) for l in kept)


def program_lines(path):
    """Lines without blanks, comments and the line of documentation at the top."""
    used, silent = set(), (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER)
    for token in tokenize.generate_tokens(io.StringIO(path.read_text()).readline):
        if token.type not in silent and not token.string.startswith('"""'):
            used |= set(range(token.start[0], token.end[0] + 1))
    return len(used)


def reasons(folder, runs):
    lines = [l.replace(" Its error:", "") for r in runs for l in text(folder / f"{r}.txt").splitlines() if not l.startswith("Your rules hold")]
    return " | ".join(f"{l} ({lines.count(l)}/{len(runs)})" for l in dict.fromkeys(lines))


rows = []
projects = {r["repository"].split("/")[1]: r for r in csv.DictReader(open(HERE.parents[2] / "data/own_code.csv")) if r["language"] == "python"}
for name, hand in HAND.items():
    folder, project = RESULTS / name, projects[name]
    runs = {r["run"]: r for r in csv.DictReader(open(folder / "runs.csv"))}

    def passed(letter):
        mine = [runs[f"{letter}{i}"] for i in range(1, 6) if f"{letter}{i}" in runs]
        return f"{sum(r['exit code'] == '0' for r in mine)}/{len(mine)}" if mine else ""
    counted = {}
    for state in ("plain", "limits"):
        kinds = tests(TESTS / name / f"tests_{state}.xml")[0]
        counted[state] = f"{kinds['passed']} passed, {kinds['failed']} failed"
    seconds = [float(runs[f"b{i}"]["seconds with the start of the container"]) for i in range(1, 6)]
    rows.append({
        "language": "python", "repository": project["repository"], "library": project["library"], "old": project["old"], "new": project["new"],
        "kind": hand["kind"], "limits_set": hand["limits_set"], "missing_options": hand["missing"],
        "patch_lines": patch_lines(HERE / f"python_{name}.patch"), "program_lines": program_lines(HERE.parent / "own" / hand["program"]),
        "extra_files": 1, "seconds_rules_old": statistics.median(seconds),
        **{f"{letter}_pass": passed(letter) for letter in "abcd"}, "c_reasons": reasons(folder, [f"c{i}" for i in range(1, 6)]),
        "check_unpatched": text(folder / "check_plain.txt").replace("\n", " | "), "check_patched": text(folder / "check_limits.txt").replace("\n", " | "),
        "tests_before": counted["plain"], "tests_after": counted["limits"], "quiet_old": hand["quiet"][0], "quiet_new": hand["quiet"][1],
        "quiet_pass": passed("q"), "outcome": hand["outcome"], "notes": hand["notes"]})
with open(HERE / sys.argv[3], "w", newline="") as file:
    writer = csv.DictWriter(file, rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
