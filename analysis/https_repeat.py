"""The updates whose HTTP and HTTPS runs differed, measured five times each: is there a change over HTTP, and over HTTPS?

Usage: python3 https_repeat.py RESULTS [PAPER_FOLDER]     Output: numbers_https.tex. A difference counts only if the two sets of five runs do not overlap (as in confirm.py).
"""
import csv
import sys
from pathlib import Path

from compare import request_changes
from confirm import group, separated
from https_compare import FAULTS, load

other_verdict = other_details = 0
for language in ("python", "java", "go"):
    names = {}
    for name in ("check5", "https5"):
        names[name] = load(f"{sys.argv[1]}/{language}/data/{name}_{language}")
    with open("../data/https_check.csv") as file:
        updates = [u for u in csv.DictReader(file) if u["language"] == language and u["calls compared"] != "0" and (u["http"] != u["https"] or u["version behaves differently"])]
    for u in updates:
        found = {}
        for name, runs in names.items():
            found[name] = set()
            for operation in ("read", "write"):
                get = lambda side, fault: runs.get((u["library"], u[side], operation, fault), [])
                if get("old", "ok") and get("new", "ok"):
                    found[name] |= {f"{operation} request" for c in request_changes(get("old", "ok"), get("new", "ok")) if group(*c) == "substantive"}
                    found[name] |= {f"{operation} {f}" for f in FAULTS if get("old", f) and get("new", f) and separated(get("old", f), get("new", f))}
        print(language, u["library"], u["old"], u["new"], "| only HTTP:", sorted(found["check5"] - found["https5"]), "| only HTTPS:", sorted(found["https5"] - found["check5"]), "| both:", len(found["check5"] & found["https5"]))
        other_verdict += bool(found["check5"]) != bool(found["https5"])
        other_details += found["check5"] != found["https5"]
with open("../data/https_check.csv") as file:
    rows = list(csv.DictReader(file))
compared = sum(r["calls compared"] != "0" for r in rows)
numbers = {"nHttpsDrawn": len(rows), "nHttpsCompared": compared, "nHttpsSame": compared - other_verdict, "nHttpsDetails": other_details}
print(numbers)
if len(sys.argv) > 2:
    Path(sys.argv[2], "numbers_https.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))
