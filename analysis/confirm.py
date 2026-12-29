"""Decide with five repetitions on each side which differences of the main run are real.

A difference is confirmed only if the two sides do not overlap: every run of the old version differs
from every run of the new one by the rule of compare.py.
Usage: python confirm.py LANGUAGE FOLDER     (the folder that holds repeat_LANGUAGE/ and repeat2_LANGUAGE/)
Output: ../data/LANGUAGE_confirmed.csv
"""
import collections
import csv
import glob
import json
import re
import sys

from compare import failure_change, request_changes


def separated(old_runs, new_runs):
    """True if every pair of runs differs and the numbers of attempts or the waits do not overlap."""
    kinds = {failure_change(a, b) for a in old_runs for b in new_runs}
    if "" in kinds:
        return ""
    if kinds == {"attempts"}:
        a, b = [r["attempts"] for r in old_runs], [r["attempts"] for r in new_runs]
        return "attempts" if max(a) < min(b) or max(b) < min(a) else ""
    return " / ".join(sorted(kinds))


# Headers that an HTTP library adds on its own, whatever service is called.
TRANSPORT = re.compile(r"header (accept-encoding|accept-charset|sec-fetch-mode|upgrade|http2-settings|transfer-encoding|"
                       r"cache-control|pragma|via|expect)$")


def group(name, before, after):
    """What kind of request difference it is; only "substantive" counts as an unannounced change of the message."""
    if name.endswith(("body bytes", "query bytes")) or name.endswith("header content-type") and before.lower() == after.lower():
        return "bytes only"
    if TRANSPORT.search(name) or name.endswith("header accept") and {before, after} <= {"None", "*/*"} or {before, after} == {"None", ""}:
        return "HTTP library"
    if re.search(r"header [\w-]*version$|query meaning (api[-_]?)?version", name):
        return "API version"
    version = r"/v\d+(\.\d+)?((alpha|beta)\d*)?(?=/)"
    if name.endswith(": path") and re.sub(version, "/V", before) == re.sub(version, "/V", after):
        return "API version"
    return "substantive"


def main():
    language, folder = sys.argv[1:3]
    # Differences that come from our program or our server address, found by reading both versions of the program.
    ours = [r for r in csv.DictReader(open("../data/adapter_effects.csv")) if r["language"] == language]
    cells = collections.defaultdict(list)
    for path in glob.glob(f"{folder}/repeat*_{language}/*.runs.jsonl"):
        for run in map(json.loads, open(path)):
            cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    detailed = collections.defaultdict(list)  # the check with detailed error bodies, if it has been made
    for path in glob.glob(f"{folder}/rich_{language}/*.runs.jsonl"):
        for run in map(json.loads, open(path)):
            detailed[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    rows, seen, counts = [], set(), collections.Counter()
    for change in csv.DictReader(open(f"../data/{language}_changes.csv")):
        fault = "ok" if change["kind"] == "request" else change["what"].split(":")[0]
        key = (change["library"], change["old"], change["new"], change["operation"])
        old, new = (cells.get((change["library"], v, change["operation"], fault), []) for v in (change["old"], change["new"]))
        # Some interfaces were renamed; then the two sides are not the same call of the program.
        same_call = {r.get("call", 0) for r in old} == {r.get("call", 0) for r in new}
        if len(old) < 5 or len(new) < 5:
            status, what = "not repeated", change["what"]
        elif change["kind"] == "request":
            if (key, "ok") in seen:
                continue
            seen.add((key, "ok"))
            for name, before, after in request_changes(old, new):
                kind = group(name, before, after) if same_call else "other call"
                if any(r["library"] == key[0] and r["new"] == key[2] and r["field"] in name for r in ours):
                    kind = "our program"
                rows.append([*key, change["level"], change["date"], "request", name, before[:300], after[:300], "confirmed", kind])
                counts["request field", "confirmed"] += 1
            continue
        else:
            kind = separated(old, new)
            status, what = ("confirmed" if kind else "not confirmed"), change["what"]
            checks = [detailed[change["library"], v, change["operation"], fault] for v in (change["old"], change["new"])]
            if kind and all(checks) and not separated(*checks):
                status = "only with a short error body"
            change["before"] = " ".join(str(r["attempts"]) for r in old) + " attempts; " + str(old[0]["block_s"]) + " s"
            change["after"] = " ".join(str(r["attempts"]) for r in new) + " attempts; " + str(new[0]["block_s"]) + " s"
        listed = any(r["library"] == key[0] and r["new"] == key[2] and r["field"] == what for r in ours)
        rows.append([*key, change["level"], change["date"], change["kind"], what, change["before"], change["after"], status,
                     "" if change["kind"] != "failure" else "our program" if listed else "failure" if same_call else "other call"])
        counts[change["kind"], status] += 1
    with open(f"../data/{language}_confirmed.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["library", "old", "new", "operation", "level", "date", "kind", "what", "before", "after", "status", "group", "counted"])
        writer.writerows(row + ["yes" if row[-1] in ("substantive", "failure") and row[-2] == "confirmed" else "no"] for row in rows)
    print(language, dict(counts))


if __name__ == "__main__":
    main()
