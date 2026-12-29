"""Make java_results.csv from the saved runs: python3 java_table.py RESULTS (the folder aws_results/java/build)."""
import csv
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = Path(sys.argv[1])
# Set by hand: kind, limits set, missing option, extra files, quiet pair, notes
HAND = json.loads((HERE / "java_hand.json").read_text())


def lines(path, start=""):
    """Lines without blanks and comments; of a patch only the added ones (a replaced line counts once)."""
    kept = [l[len(start):].strip() for l in path.read_text().splitlines() if l.startswith(start) and not l.startswith("+++")]
    return sum(bool(l) and not l.startswith(("//", "/*", "*")) for l in kept)


def read(path):
    said, code, seconds = re.fullmatch(r"(.*?)exit (\d+) seconds (\S+)\n", path.read_text(), re.S).groups()
    return {"code": int(code), "seconds": float(seconds), "said": [line for line in said.splitlines() if line]}


def short(said):
    """Without the long 'body bytes' texts: the single values follow them, or, if none does, only the bytes differ."""
    kept = []
    for line in said:
        name = line.split(":")[0]
        if "body bytes" in line and len(line) > 200:
            if any(other.startswith(name + ": body meaning") for other in said):
                continue
            line = name + ": body bytes (only the bytes, see notes)"
        kept.append(line)
    return kept


def tests(path):
    results = list(json.loads(path.read_text())["results"].values())
    return f"{results.count('passed')} passed, {results.count('failed')} failed"


rows = []
for project in csv.DictReader(open(HERE.parents[2] / "data/own_code.csv")):
    if project["language"] != "java" or project["outcome"] not in ("changed", "same"):
        continue
    name = project["repository"].split("/")[1]
    hand = HAND[name]
    runs = {letter: [read(RESULTS / f"{name}.{state}.{i}.txt") for i in range(1, 6)] for letter, state in
            {"a": "plain.old", "b": "limits.old", "c": "limits.new", "d": "plain.new", "q": "quiet.q2"}.items()}
    green = {k: sum(r["code"] == 0 for r in v) for k, v in runs.items()}
    reasons = dict.fromkeys(line for r in runs["c"] if r["code"] for line in short(r["said"]) if "rules hold" not in line)
    if any(0 < n < 5 for n in green.values()):
        outcome = "unstable"
    elif green["b"] < 5:
        outcome = "not green before"
    else:
        outcome = "caught" if green["c"] == 0 else "harmless with limits" if project["part"] == "failure" else "missed"
    if green["q"] < 5:
        outcome += "; false alarm"
    program = HERE.parent / "own" / f"java_{name.replace('-', '_')}"
    rows.append({"language": "java", **{k: project[k] for k in ("repository", "library", "old", "new")}, "kind": hand["kind"],
                 "limits_set": hand["limits_set"], "missing_options": hand["missing"], "patch_lines": lines(HERE / f"java_{name}.patch", "+"),
                 "program_lines": sum(lines(f) for f in program.glob("*.java")), "extra_files": hand["extra_files"],
                 "seconds_rules_old": round(statistics.median(r["seconds"] for r in runs["b"]), 1),
                 **{f"{k}_pass": f"{green[k]}/5" for k in "abcd"}, "c_reasons": " | ".join(reasons),
                 "check_unpatched": " | ".join(short(read(RESULTS / f"{name}.plain.check.txt")["said"])), "check_patched": " | ".join(short(read(RESULTS / f"{name}.limits.check.txt")["said"])),
                 "tests_before": tests(RESULTS / f"{name}.tests_before.json"), "tests_after": tests(RESULTS / f"{name}.tests_after.json"),
                 "quiet_old": hand["quiet"][0], "quiet_new": hand["quiet"][1], "quiet_pass": f"{green['q']}/5", "outcome": outcome, "notes": hand["notes"]})
with open(HERE / "java_results.csv", "w", newline="") as file:
    table = csv.DictWriter(file, rows[0], lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
for row in rows:
    print(*[row[k] for k in ("repository", "patch_lines", "program_lines", "seconds_rules_old", "a_pass", "b_pass", "c_pass", "d_pass", "quiet_pass", "outcome")], sep=" | ")
