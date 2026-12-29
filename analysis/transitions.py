"""Compare neighbouring versions and write one row per transition and operation.

Usage: python transitions.py python|node|java|go [folder with the results, default ..]
Output: ../data/LANGUAGE_transitions.csv, _changes.csv, _unmeasurable.csv, _control.csv
"""
import collections
import csv
import glob
import json
import re
import sys
from pathlib import Path

from compare import failure_change, request_changes

FAULTS = ("503", "429_ra", "reset", "stall", "once_reset")


FOLDERS = {"python": ["data/batches", "data/pilot_batches"], "node": ["languages/data/batches_node"],
           "java": ["languages/data/batches_java"], "go": ["languages/data/batches_go"]}


def release(version):
    """1.2.3, v1.2.3, 1.2.3.RELEASE and 1.2.post1 as a tuple of numbers."""
    numbers = [int(n) for n in re.findall(r"\d+", version.split("+")[0])]
    return tuple(numbers + [0] * (4 - len(numbers)))


def excluded(language):
    """Libraries that were measured or planned but do not fit the study (excluded.csv)."""
    rows = csv.DictReader(open(Path(__file__).with_name("excluded.csv")))
    return {row["library"] for row in rows if row["language"] == language}


def load(language="python", root=".."):
    """Return {library: {version: {operation: {fault: [runs]}}}} and the release dates."""
    data, dates = {}, {}
    # data/fix*: libraries measured again in full after a correction of their client; they replace the first run.
    for path in sorted(p for folder in FOLDERS[language] for p in glob.glob(f"{root}/{folder}/*.done")) + \
            sorted(glob.glob(f"{root}/data/fix*_{language}/*.done")):
        base = path[: -len(".done")]
        for line in open(base + ".versions.jsonl"):
            v = json.loads(line)
            dates[v["library"], v["version"]] = v["released"]
            data.setdefault(v["library"], {})[v["version"]] = {}
        for line in open(base + ".runs.jsonl"):
            r = json.loads(line)
            cells = data[r["library"]][r["version"]].setdefault(r["operation"], {})
            cells.setdefault(r["fault"], []).append(r)
    for library in excluded(language):
        data.pop(library, None)
    return data, dates


def measurable(cells):
    ok = cells.get("ok", [])
    return len(ok) == 2 and all(r["attempts"] and not r["error"] for r in ok)


def pairs(versions, dates, library):
    """Previous version of the same major line, or the latest older line published before."""
    ordered = sorted(versions, key=release)
    for new in ordered:
        older = [v for v in ordered if release(v) < release(new) and dates[library, v] < dates[library, new]]
        if older:
            yield older[-1], new


def level(old, new):
    a, b = release(old), release(new)
    return "major" if a[0] != b[0] else "minor" if a[1] != b[1] else "patch"


def main():
    language, root = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".."
    data, dates = load(language, root)
    transitions, changes, bad, control = [], [], [], []
    for library, versions in data.items():
        for operation in ("read", "write"):
            good = [v for v, ops in versions.items() if measurable(ops.get(operation, {}))]
            for v in versions:
                ok = versions[v].get(operation, {}).get("ok")
                if v not in good and (ok or not versions[v]):
                    bad.append((library, v, operation, (ok[0]["error"] or "no request") if ok else "not installed"))
            for old, new in pairs(good, dates, library):
                a, b = versions[old][operation], versions[new][operation]
                fields = request_changes(a["ok"], b["ok"])
                names = {name.split(": ", 1)[-1] for name, _, _ in fields}
                meaning = names - {"body bytes", "query bytes"}
                found = {f: failure_change(a[f][0], b[f][0]) for f in FAULTS if f in a and f in b}
                failures = {f: kind for f, kind in found.items() if kind}
                key = (library, old, new, level(old, new), dates[library, new][:10], operation)
                transitions.append(key + (int(bool(meaning)), int(bool(names) and not meaning), int(bool(failures)), len(found)))
                for name, before, after in fields:
                    changes.append(key + ("request", name, before[:300], after[:300]))
                for fault, kind in failures.items():
                    summary = [f"{r['attempts']} attempts, {'>=660' if r['censored'] else r['block_s']} s, {r['error'][:60] or 'ok'}"
                               for r in (a[fault][0], b[fault][0])]
                    changes.append(key + ("failure", f"{fault}: {kind}", *summary))
            for v in good:
                for fault, runs in versions[v][operation].items():
                    if fault != "ok" and len(runs) == 2:
                        control.append((library, v, operation, fault, failure_change(*runs)))
    head = ["library", "old", "new", "level", "date", "operation"]
    for name, header, rows in (
            ("transitions", head + ["request_meaning", "request_bytes_only", "failure", "faults_compared"], transitions),
            ("changes", head + ["kind", "what", "before", "after"], changes),
            ("unmeasurable", ["library", "version", "operation", "reason"], bad),
            ("control", ["library", "version", "operation", "fault", "difference"], control)):
        with open(f"../data/{language}_{name}.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
    print(len(data), "libraries,", len(transitions), "transition-operations,", len(bad), "unmeasurable")
    print("changed: request meaning", sum(t[6] for t in transitions), "bytes only", sum(t[7] for t in transitions),
          "failure", sum(t[8] for t in transitions))
    print("control cells", len(control), "different", sum(bool(c[4]) for c in control))
    print("unmeasurable by library:", collections.Counter(b[0] for b in bad).most_common(20))


if __name__ == "__main__":
    main()
