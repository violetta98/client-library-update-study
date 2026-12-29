"""Find the exact release of every confirmed change, round by round, and prepare the test of its origin.

Each round measures up to 7 evenly spaced releases between the last one that behaves like the old version and the
first one that behaves like the new version. When the two are neighbours, the release is known.
Origin: the last old release is measured again with the other packages as of the day of the changed release. If it
then behaves like the new version, the change came from a dependency and not from the library itself.

Usage: python plan_bisect.py LANGUAGE FOLDER ROUND
FOLDER holds repeat_LANGUAGE/ and the results of earlier rounds, bisect1_LANGUAGE/ and so on.
Output: ../data/bisectROUND_LANGUAGE_{versions,cells}.jsonl, ../data/origin_LANGUAGE_*.jsonl, ../data/LANGUAGE_exact.csv
The lists of releases are saved in ../data/releases_LANGUAGE.json; the network is needed only for a library that is not there.
"""
import collections
import csv
import glob
import json
import sys
from pathlib import Path

from compare import failure_change, request_changes
from transitions import release

sys.path[:0] = ["../harness", "../languages"]


def registry(language, library):
    """{version: (date, module)} of all final releases, from the package registry."""
    if language == "python":
        import install
        return {v: (t[:19], "") for v, t in install.releases(library).items()}
    import prepare
    found = prepare.go_releases(library, every=True) if language == "go" else prepare.RELEASES[language](library)
    return {v: (t[:19], module) for v, (t, module) in found.items() if prepare.number(v)}


def releases(language, libraries):
    """{library: {version: (date, module)}}, from the saved lists where possible."""
    path = Path(f"../data/releases_{language}.json")
    saved = json.loads(path.read_text()) if path.exists() else {}
    missing = sorted(set(libraries) - set(saved))
    for library in missing:
        saved[library] = registry(language, library)
    if missing:
        path.write_text(json.dumps(saved, indent=0, sort_keys=True) + "\n")
    return saved


def like(runs, old, new, fault, fields):
    """Does this release behave like the old or like the new version? Requests: only the fields that count."""
    if not runs or (fault == "ok" and any(r["error"] or not r["attempts"] for r in runs)):
        return "unknown"
    if fault == "ok":
        to_old, to_new = (sum(name in fields for name, _, _ in request_changes(*pair)) for pair in ((old, runs), (runs, new)))
    else:
        to_old = sum(bool(failure_change(a, r)) for a in old for r in runs)
        to_new = sum(bool(failure_change(r, b)) for b in new for r in runs)
    return "old" if to_old < to_new else "new" if to_new < to_old else "unknown"


def main():
    language, folder, number_of_round = sys.argv[1:]
    cells = collections.defaultdict(list)
    for path in glob.glob(f"{folder}/repeat*_{language}/*.runs.jsonl") + glob.glob(f"{folder}/bisect*_{language}/*.runs.jsonl"):
        for run in map(json.loads, open(path)):
            cells[run["library"], run["version"], run["operation"], run["fault"]].append(run)
    broken = set()  # releases that could not be built
    for path in glob.glob(f"{folder}/bisect*_{language}/*.done"):
        for v in map(json.loads, open(path[: -len("done")] + "versions.jsonl")):
            if not v.get("python") and not v.get("variant"):
                broken.add((v["library"], v["version"]))
    changes = collections.defaultdict(set)
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        if row["status"] == "confirmed" and row["counted"] == "yes":
            fault = "ok" if row["kind"] == "request" else row["what"].split(":")[0]
            changes[row["library"], row["old"], row["new"], row["operation"], fault].add(row["what"])
    known = releases(language, {library for library, *_ in changes})
    versions, wanted, origin, exact = {}, set(), {}, []
    for library, old, new, operation, fault in sorted(changes):
        found = known[library]
        line = [v for v in sorted(found, key=release) if release(old) < release(v) < release(new)
                and found[v][0] <= found[new][0]]
        # A release can be older than the "old" version, which may be a late patch of the previous line (8.0.0 before 7.4.1).
        a, b = cells[library, old, operation, fault], cells[library, new, operation, fault]
        low, high = old, new
        skipped = []
        for version in line:
            if (library, version) in broken:
                skipped.append(version)
                continue
            runs = cells.get((library, version, operation, fault))
            if runs is None:
                continue
            side = like(runs, a, b, fault, changes[library, old, new, operation, fault])
            if side == "old":
                low = version
            elif side == "new":
                high = version
                break
            else:
                skipped.append(version)
        between = [v for v in line if release(low) < release(v) < release(high) and v not in skipped]
        if between:
            step = max(1, len(between) // 8 + 1)
            for version in between[step // 2::step][:7]:
                wanted.add((library, version, operation, fault))
                versions[library, version] = {"library": library, "version": version, "released": found[version][0],
                                              **({"module": found[version][1]} if found[version][1] else {})}
        else:
            origin[library, low, operation, fault] = found[high][0]
        exact.append([library, old, new, operation, fault, low, high, found[high][0][:10], len(line), len(between),
                      " ".join(v for v in skipped if release(low) < release(v) < release(high))])
    with open(f"../data/{language}_exact.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["library", "old", "new", "operation", "fault", "last_old", "first_new", "date", "releases_between",
                         "still_open", "not_measurable"])
        writer.writerows(exact)

    def save(name, rows, chosen):
        with open(f"../data/{name}_{language}_versions.jsonl", "w") as out:
            out.writelines(json.dumps(row) + "\n" for row in rows)
        with open(f"../data/{name}_{language}_cells.jsonl", "w") as out:
            for cell in sorted(chosen):
                out.write(json.dumps(dict(zip(("library", "version", "operation", "fault"), cell))) + "\n")

    save(f"bisect{number_of_round}", versions.values(), wanted)
    if language in ("python", "node"):  # Java and Go releases name the exact versions of their dependencies
        # One release may be the last old one of several changes with different dates: the latest date is used.
        latest = {}
        for (library, version, _, _), date in origin.items():
            latest[library, version] = max(date, latest.get((library, version), ""))
        save("origin", [{"library": l, "version": v, "released": d} for (l, v), d in latest.items()], origin)
    print(language, len(changes), "changes,", len(versions), "releases to measure in round", number_of_round, "|",
          sum(not row[9] for row in exact), "exact")


if __name__ == "__main__":
    main()
