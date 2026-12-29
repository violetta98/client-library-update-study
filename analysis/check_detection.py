"""Positive and negative control of the comparison, on the real recordings.

Every measured cell is compared with itself (must be silent) and with copies that contain
one planted change (must be found). Usage: python check_detection.py python|node|java|go [folder with the results]
"""
import collections
import copy
import json
import sys

from compare import failure_change, request_changes
from transitions import load, measurable


def edit(kind, runs):
    """Plant one change of the given kind; return None if it does not apply."""
    runs = copy.deepcopy(runs)
    for i, run in enumerate(runs):
        request = run["requests"][-1]
        if kind == "new header":
            request["headers"].append(["x-planted", "1"])
        elif kind == "new random header":
            request["headers"].append(["x-planted", f"key{i}"])
        elif kind == "path":
            request["path"] = "/planted" + request["path"]
        elif kind == "query":
            request["path"] += ("&" if "?" in request["path"] else "?") + "planted=1"
        elif kind == "extra request":
            run["requests"].append(copy.deepcopy(request))
        elif kind == "JSON value":
            try:
                body = json.loads(request["body"])
            except ValueError:
                return None
            if not isinstance(body, dict):
                return None
            request["body"] = json.dumps({**body, "planted": 1})
    return runs


def main():
    data, _ = load(*sys.argv[1:])
    found, silent = collections.defaultdict(list), []
    for library, versions in data.items():
        for version, operations in versions.items():
            for operation, cells in operations.items():
                if not measurable(cells):
                    continue
                silent.append(not request_changes(cells["ok"], cells["ok"][::-1]))
                for kind in ("new header", "new random header", "path", "query", "extra request", "JSON value"):
                    planted = edit(kind, cells["ok"])
                    if planted:
                        found[kind].append(bool(request_changes(cells["ok"], planted)))
                for fault in ("503", "429_ra", "reset", "stall"):
                    for run in cells.get(fault, [])[:1]:
                        silent.append(not failure_change(run, run))
                        if not run["censored"]:
                            more = run["attempts"] + (1 if run["attempts"] < 10 else run["attempts"])
                            found["more attempts"].append(bool(failure_change(run, {**run, "attempts": more})))
                        if fault == "stall" and not run["censored"]:
                            found["limit removed"].append(bool(failure_change(run, {**run, "censored": True})))
    print(f"no change planted: {sum(silent)} of {len(silent)} silent")
    for kind, results in found.items():
        print(f"{kind}: {sum(results)} of {len(results)} found")


if __name__ == "__main__":
    main()
