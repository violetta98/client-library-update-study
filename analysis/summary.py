"""Numbers and tables of RQ1 for the paper.

Usage: python summary.py [PAPER_FOLDER]      Input: ../data/LANGUAGE_{transitions,confirmed,control}.csv
Output: ../data/summary.csv; with a paper folder also numbers_rq1.tex and table_rq1.tex there
"""
import collections
import csv
import math
import random
import sys
from pathlib import Path

LANGUAGES = {"python": "Python", "node": "Node.js", "java": "Java", "go": "Go"}
LEVELS = ("patch", "minor", "major", "0.x")


def wilson(k, n, z=1.96):
    if not n:
        return 0, 0
    p = k / n
    middle, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0, middle - half), min(1, middle + half)


def by_library(all_updates, changed, times=5000):
    """95% interval of the share when whole libraries are drawn again."""
    size, hits = collections.Counter(u[0] for u in all_updates), collections.Counter(u[0] for u in changed)
    names, draw = sorted(size), random.Random(20261227)
    shares = []
    for _ in range(times):
        sample = draw.choices(names, k=len(names))
        shares.append(sum(hits[n] for n in sample) / sum(size[n] for n in sample))
    shares.sort()
    return shares[int(times * .025)], shares[int(times * .975)]


def level(row):
    return "0.x" if row["old"].lstrip("v").startswith("0.") else row["level"]


def direction(row):
    """What the change does to the caller."""
    import re
    what = row["what"].split(": ", 1)[1]
    first = lambda text: [float(x) for x in re.findall(r"[\d.]+", text.split("attempts")[0])]
    if "limit" in what:
        before, after = (re.search(r"([\d.]+|None) s", row[k])[1] for k in ("before", "after"))
        return "limit removed" if after == "None" else "limit added" if before == "None" else \
            "longer wait" if float(after) > float(before) else "shorter wait"
    a, b = first(row["before"]), first(row["after"])
    return "more attempts" if sum(b) > sum(a) else "fewer attempts" if sum(b) < sum(a) else "other outcome"


def read(language):
    rows = list(csv.DictReader(open(f"../data/{language}_transitions.csv")))
    found = [r for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")) if r["status"] == "confirmed"]
    return rows, found


def update(row):
    return row["library"], row["old"], row["new"]


def main():
    out, tex, table = [], [], []
    total = collections.Counter()
    for language, title in LANGUAGES.items():
        rows, found = read(language)
        levels = {update(r): level(r) for r in rows}
        changed = {k: {update(r) for r in found if r["counted"] == "yes" and (k == "any" or r["kind"] == k)} for k in ("any", "request", "failure")}
        n, libraries = len(levels), len({u[0] for u in levels})
        line = {"language": title, "libraries": libraries, "libraries changed": len({u[0] for u in changed["any"]}), "updates": n}
        for kind, updates in changed.items():
            low, high = wilson(len(updates), n)
            line[kind], line[kind + " %"], line[kind + " ci"] = len(updates), round(100 * len(updates) / n, 1), f"{100 * low:.1f}-{100 * high:.1f}"
        low, high = by_library(levels, changed["any"])
        line["ci by library"] = f"{100 * low:.1f}-{100 * high:.1f}"
        for name in LEVELS:
            own = {u for u, l in levels.items() if l == name}
            line[name], line[name + " changed"] = len(own), len(own & changed["any"])
        for group in ("API version", "HTTP library", "bytes only"):
            line[group] = len({update(r) for r in found if r["group"] == group} - changed["any"])
        ways = collections.defaultdict(set)
        for row in found:
            if row["counted"] == "yes" and row["kind"] == "failure":
                ways[direction(row)].add(update(row))
        line.update({k: len(v) for k, v in ways.items()})
        out.append(line)
        for key in ("libraries", "libraries changed", "updates", "any", "request", "failure", *LEVELS, *(l + " changed" for l in LEVELS)):
            total[key] += line[key]
        total.update({k: len(v) for k, v in ways.items()})
        ci = line["ci by library"].replace("-", "--")
        table.append(f"{title} & {libraries} & {n:,} & {line['any']} & {line['any %']} ({ci}) & {line['request']} & {line['failure']} & {line['libraries changed']}\\\\")
    fields = sorted({k for line in out for k in line} | set(total), key=lambda k: next((i for i, x in enumerate(out[0]) if x == k), 99))
    out.append({"language": "All", **total})
    with open("../data/summary.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, ["language"] + [f for f in fields if f != "language"], restval=0)
        writer.writeheader()
        writer.writerows(out)
    for line in out:
        print({k: v for k, v in line.items()})
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        table.append(f"\\midrule All & {total['libraries']} & {total['updates']:,} & {total['any']} & {100 * total['any'] / total['updates']:.1f} & "
                     f"{total['request']} & {total['failure']} & {total['libraries changed']}\\\\")
        (folder / "table_rq1.tex").write_text("\n".join(table) + "\n")
        names = {"libraries": "nLibraries", "updates": "nUpdates", "any": "nChanged", "request": "nRequest", "failure": "nFailure", "libraries changed": "nLibrariesChanged"}
        (folder / "numbers_rq1.tex").write_text(f"\\newcommand{{\\nChangedPct}}{{{100 * total['any'] / total['updates']:.1f}}}\n" + f"\\newcommand{{\\nFailurePct}}{{{100 * total['failure'] / total['updates']:.1f}}}\n" + "".join(f"\\newcommand{{\\{v}}}{{{total[k]:,}}}\n" for k, v in names.items()))


if __name__ == "__main__":
    main()
