"""Build the oldest, middle and newest version of some libraries and make one successful call each.

Usage: python3 check_adapters.py node|java|go [library ...]     (on the host; uses Docker)
Only the success of single calls is shown. Versions are never compared here.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
language, wanted = sys.argv[1], sys.argv[2:]
rows = {}
for row in map(json.loads, open(HERE / "data" / f"versions_{language}.jsonl")):
    if not wanted or row["library"] in wanted:
        rows.setdefault(row["library"], []).append(row)
name = f"check_{language}_{os.getpid()}"
listing, result = HERE / "data" / f"{name}.jsonl", HERE / "data" / f"{name}.runs.jsonl"
with open(listing, "w") as out:
    for versions in rows.values():
        for i in sorted({0, len(versions) // 2, len(versions) - 1}):
            out.write(json.dumps(versions[i]) + "\n")
base = ["docker", "run", "--rm", "--cpus", "3", "-v", f"{HERE.parent}:/study", "-v", f"{name}:/envs", "-w", "/study/languages"]
image = "client-update-languages"
try:
    subprocess.run([*base, image, "python", "prepare.py", "batch", language, f"data/{listing.name}"])
    subprocess.run([*base, "--network", "none", image, "python", "measure.py", language, f"data/{listing.name}",
                    f"data/{result.name}", "--faults", "ok", "--limit", "60", "--parallel", "4"])
    good = total = 0
    for run in map(json.loads, open(result)):
        fine = run["attempts"] == 1 and not run["error"]
        good, total = good + fine, total + 1
        if not fine:
            seen = [f"{r['method']} {r['path'][:80]}" for r in run["requests"]]
            print("BAD", run["library"], run["version"], run["operation"], run["attempts"], "attempts", run["error"][:250], seen[:4])
    print(good, "of", total, "calls succeeded")
finally:
    subprocess.run(["docker", "volume", "rm", name], capture_output=True)
    listing.unlink(missing_ok=True)
    result.unlink(missing_ok=True)
