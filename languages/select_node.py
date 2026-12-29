"""Apply the selection rules to the Node.js libraries: rank up to 12,000 in the download ranking,
at least 10 final releases since 2020, and one since 2025. Pilot libraries stay in and are marked.

Usage: python3 select_node.py      Output: node/selection.csv; removes failing libraries from node/libraries.json
"""
import csv
import json
import time

from prepare import node_releases, number

ranks = {r["package"]: int(r["rank"]) for r in csv.DictReader(open("data/ranking_npm.csv"))}
libraries = json.load(open("node/libraries.json"))
rows = []
for name, settings in libraries.items():
    dates = [t for v, (t, _) in node_releases(name).items() if number(v) and t >= "2020"]
    time.sleep(0.5)
    rank, reason = ranks.get(name), ""
    if not rank or rank > 12000:
        reason = "rank above 12,000"
    elif len(dates) < 10:
        reason = "fewer than 10 releases since 2020"
    elif max(dates) < "2025":
        reason = "no release since 2025"
    decision = "pilot" if settings.get("pilot") else "excluded" if reason else "selected"
    rows.append([name, rank or "", len(dates), max(dates)[:10] if dates else "", decision, reason])
with open("node/selection.csv", "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["package", "rank", "releases_since_2020", "last_release", "decision", "reason"])
    writer.writerows(sorted(rows, key=lambda r: r[1] or 10**6))
drop = {r[0] for r in rows if r[4] == "excluded"}
kept = {n: s for n, s in libraries.items() if n not in drop}
with open("node/libraries.json", "w") as out:
    out.write("{\n" + ",\n".join(f" {json.dumps(n)}: {json.dumps(s)}" for n, s in kept.items()) + "\n}\n")
print(len(kept), "kept;", "dropped:", [(r[0], r[5]) for r in rows if r[4] == "excluded"])
print("pilot libraries that miss a rule:", [(r[0], r[5]) for r in rows if r[4] == "pilot" and r[5]])
