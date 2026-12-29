"""Print the numbers of the Node.js build test from the saved outputs: python3 node_table.py FOLDER"""
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path


def read(path):
    lines = path.read_text().splitlines()
    code, seconds = re.match(r"exit (\d+), seconds ([\d.]+)", lines[-1]).groups()
    reasons = [re.sub(r"(body (bytes|meaning)[^:]*).*", r"\1 (...)", line[:150]) for line in lines[:-1] if "hold under" not in line and "difference(s)" not in line]
    return int(code), float(seconds), reasons


for folder in sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir()):
    print("==", folder.name)
    for state in sorted({p.name.split(".")[0] for p in folder.glob("*.record.txt")}):
        for side in ("old", "new"):
            runs = [read(p) for p in sorted(folder.glob(f"{state}.rules.{side}.*.txt"))]
            if runs:
                print(f"  {state} {side}: passed {sum(r[0] == 0 for r in runs)}/{len(runs)}, seconds median {statistics.median(r[1] for r in runs)}",
                      f"({min(r[1] for r in runs)}-{max(r[1] for r in runs)})")
                for reason, count in Counter(x for r in runs for x in r[2]).items():
                    print(f"      {count}x {reason}")
        if (folder / f"{state}.check.txt").exists():
            print(f"  {state} check:", *read(folder / f"{state}.check.txt"))
    for file in sorted(folder.glob("tests.*.json")):
        tests = json.loads(file.read_text())
        print(" ", file.name, "exit", tests["code"], dict(Counter(tests["results"].values())))
