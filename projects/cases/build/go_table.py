"""Make go_results.csv from the saved runs: python3 go_table.py RESULTS (the folder aws_results/go/build)."""
import csv
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = Path(sys.argv[1])
# Set by hand: kind, limits set, missing option, extra files, notes
HAND = json.loads((HERE / "go_hand.json").read_text())


def lines(path, start=""):
    """Lines without blanks and comments; of a patch only the added ones (a replaced line counts once)."""
    kept = [l[len(start):].strip() for l in path.read_text().splitlines() if l.startswith(start) and not l.startswith("+++")]
    return sum(bool(l) and not l.startswith(("//", "#")) for l in kept)


def read(path):
    text = path.read_text()
    return {"code": int(re.search(r"^exit (\d+)", text, re.M)[1]), "seconds": float(re.search(r"^seconds (\S+)", text, re.M)[1]),
            "said": text.split("\n", 1)[1].split("\nexit ")[0]}


def tests(path):
    results = list(json.loads(path.read_text())["results"].values())
    return f"{results.count('passed')} passed, {results.count('failed')} failed"


rows, everything = [], []
own = [r for r in csv.DictReader(open(HERE.parents[2] / "data/own_code.csv")) if r["language"] == "go" and r["outcome"] in ("changed", "same")]
for project in own:
    name = project["repository"].replace("/", "_")
    hand, folder = HAND[name], RESULTS / name
    runs = {k: [read(folder / f"runs/{k}{i}.txt") for i in range(1, 6) if (folder / f"runs/{k}{i}.txt").exists()] for k in "abcdq"}
    passed = {k: f"{sum(r['code'] == 0 for r in v)}/{len(v)}" if v else "" for k, v in runs.items()}
    reasons = sorted({line for r in runs["c"] if r["code"] for line in r["said"].splitlines() if line != "Your rules hold under every failure."})
    if not (folder / "runs/quiet.json").exists():
        runs["q"], passed["q"] = [], ""
    checks = [read(folder / f"runs/check_{s}patched.txt")["said"].replace("\n", " | ") for s in ("un", "")]
    program = HERE / f"go_{name}.go"
    program = program if program.exists() else HERE.parent / "own" / (f"go_{name}.sh" if name == "hetznercloud_cli" else f"go_{name}.go")
    everything += [r["seconds"] for r in runs["b"]]
    quiet = hand.get("quiet", ["", ""])
    b, c = (sum(r["code"] == 0 for r in runs[k]) for k in "bc")
    unstable = any(len({r["code"] for r in runs[k]}) > 1 for k in "abcd")
    outcome = "unstable" if unstable else "not green before" if b < 5 else "caught" if c == 0 else \
        "harmless with limits" if project["part"] == "failure" else "missed"
    alarms = sum(r["code"] != 0 for r in runs["q"])
    if alarms:
        outcome += f"; step 5 fails {alarms} of 5"
    rows.append({"language": "go", "repository": project["repository"], "library": project["library"], "old": project["old"], "new": project["new"],
                 "kind": hand["kind"], "limits_set": hand["limits_set"], "missing_options": hand["missing"],
                 "patch_lines": lines(HERE / f"go_{name}.patch", "+"), "program_lines": lines(program), "extra_files": hand["extra_files"],
                 "seconds_rules_old": round(statistics.median(r["seconds"] for r in runs["b"]), 1),
                 **{f"{k}_pass": passed[k] for k in "abcd"}, "c_reasons": " | ".join(reasons), "check_unpatched": checks[0], "check_patched": checks[1],
                 "tests_before": tests(folder / "tests_old.json"), "tests_after": tests(folder / "tests_old-limits.json"),
                 "quiet_old": quiet[0], "quiet_new": quiet[1], "quiet_pass": passed["q"], "outcome": outcome, "notes": hand["notes"]})
with open(HERE / "go_results.csv", "w", newline="") as file:
    table = csv.DictWriter(file, rows[0], lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
for row in rows:
    print(*[row[k] for k in ("repository", "patch_lines", "program_lines", "seconds_rules_old", "a_pass", "b_pass", "c_pass", "d_pass", "quiet_pass", "outcome")], sep=" | ")
