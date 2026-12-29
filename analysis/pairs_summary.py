"""Summarise the tests of the projects with the old and the new library version.

Usage: python pairs_summary.py FOLDER     (holds LANGUAGE/pairs/*.runs.json)
Output: ../data/pairs.csv, one row per project and update.
"stable" tests passed in all runs with the old version; a project needs at least ten. A test notices the update if it fails in all runs with the new one.
"uses library" tests fail when every function of the library is replaced by an error; "connects" tests fail
when no connection at all can be opened, not even to the same machine.
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

from archived import archived, current_names
from summary import wilson
from transitions import excluded

NAMES = {"python": "Python", "node": "Node.js", "java": "Java", "go": "Go"}


def passed(run):
    return {name for name, result in run["results"].items() if result == "passed"}


def other_major(record):
    """Java and Go projects name one version. An update inside another major version is not one that they would get."""
    own = re.findall(r"\d+", str(record.get("range") or ""))
    if record["language"] in ("python", "node") or not own:
        return False
    return own[0] not in {re.findall(r"\d+", record[side])[0] for side in ("old", "new")}


def not_allowed(record):
    """Node.js projects that keep the range in another file. None of those that ran allows the update (../data/node_ranges.csv)."""
    return str(record.get("range")).startswith(("catalog:", "workspace:"))


def number(version):
    return tuple(int(x) for x in re.findall(r"\d+", version)[:4])


def counted_kinds():
    """For every library: its releases with a change that counts, and the kinds of change."""
    kinds = collections.defaultdict(list)
    for language in NAMES:
        with open(f"../data/visibility_final_{language}.csv") as file:
            for r in csv.DictReader(file):
                kinds[language, r["library"]].append((r["new"], r["kind"]))
    return kinds


def changes_between(row, kinds):
    """The kinds of counted change that a project gets with this update. Empty: a later rule no longer counts the change."""
    old, new = number(row["old"]), number(row["new"])
    return {kind for release, kind in kinds[row["language"], row["library"]] if release == row["new"] or old < number(release) <= new}


def describe(record):
    runs = collections.defaultdict(list)
    for run in record["runs"]:
        # Some tests carry the folder of the project in their name, and this folder differs between the two sides.
        run["results"] = {re.sub(r"/work/(env-)?(old|new)\b", "/work", name): state for name, state in run["results"].items()}
        runs[run["side"], run["kind"]].append(run)
    old, new = runs["old", "plain"], runs["new", "plain"]
    row = {k: record.get(k) for k in ("language", "library", "old", "new", "repository", "stars", "commit", "root")}
    if not old or not old[0]["results"]:
        return dict(row, status="tests do not start")
    if len(old) < 3 or len(new) < 3:
        return dict(row, status="time limit or unstable")
    stable = set.intersection(*map(passed, old))
    if len(stable) < 10:
        return dict(row, status="fewer than ten tests pass")
    # Some test names hold random values, so a missing test counts only if the whole run reports a failure.
    fine = [passed(run) | (set() if run["code"] else stable - set(run["results"])) for run in new]
    noticed = stable - set.union(*fine)
    status = "other major version" if other_major(record) else "range does not allow the update" if not_allowed(record) else "tested"
    row.update(status=status, tests=len(old[0]["results"]), stable=len(stable), noticed=len(noticed), examples=" | ".join(sorted(noticed)[:3]))
    without, offline = runs["old", "no library"], runs["old", "no connection"]
    if without:
        uses = stable - passed(without[0])
        row["uses library"] = len(uses)
        row["noticed by those"] = len(noticed & uses)
        if offline:
            row["uses library and connects"] = len(uses - passed(offline[0]))
    if offline:
        row["connects"] = len(stable - passed(offline[0]))
    return row


def main():
    rows = [describe(json.loads(path.read_text())) for path in sorted(Path(sys.argv[1]).glob("*/pairs/*.runs.json"))]
    closed, kinds, names = archived(), counted_kinds(), current_names()
    seen = set()
    rows.sort(key=lambda r: (r["language"], r["library"], r["repository"].lower() != names.get(r["repository"].lower(), r["repository"].lower())))
    for row in rows:
        if row["repository"].lower() in closed:
            row["status"] = "archived repository"
        elif row["status"] == "tested":
            found = changes_between(row, kinds)
            row["change"] = " ".join(sorted({"request" if kind == "request" else "failure" for kind in found}))
            if not found:
                row["status"] = "change not counted"
        row["now"] = names.get(row["repository"].lower(), row["repository"].lower())
        update = (row["now"], row["language"], row["library"], row["old"], row["new"], row["root"])
        if row["status"] == "tested" and update in seen:
            row["status"] = "same repository under an old name"
        seen.add(update)
    rows = [r for r in rows if r["library"] not in excluded(r["language"])]
    fields = ["language", "library", "old", "new", "repository", "now", "stars", "commit", "root", "status", "tests", "stable", "noticed",
              "uses library", "noticed by those", "connects", "uses library and connects", "change", "examples"]
    with open("../data/pairs.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)
    for language in [*NAMES, None]:
        mine = [r for r in rows if language in (None, r["language"])]
        good = [r for r in mine if r["status"] == "tested"]
        using = [r for r in good if r.get("uses library")]
        loud = [r for r in good if r["noticed"]]
        print(NAMES.get(language, "All"), dict(collections.Counter(r["status"] for r in mine)), "| tests use the library:", len(using),
              "| and connect:", sum(bool(r.get("uses library and connects")) for r in using), "| noticed:", len(loud), "of", len(good),
              [round(100 * x, 1) for x in wilson(len(loud), len(good))] if good else "", "| libraries", len({r["library"] for r in good}),
              "| median tests", sorted(r["stable"] for r in good)[len(good) // 2] if good else "")
        if language:
            for r in [r for r in mine if r.get("noticed")]:
                print("    ", r["library"], r["old"], r["new"], r["repository"], r["status"], r["noticed"], "of", r["stable"], r["examples"][:150])


if __name__ == "__main__":
    main()
