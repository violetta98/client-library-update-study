"""What do the counted changes consist of, and how much does the main share depend on our rules?

Usage: python consequences.py [PAPER_FOLDER]     Input: ../data/LANGUAGE_{transitions,confirmed}.csv, duplicates_LANGUAGE.csv
Output: ../data/consequences.csv; with a paper folder also table_consequences.tex and numbers_rules.tex there
Request changes are put into one class each (the first that fits); an update can have several changes under failure.
"""
import csv
import json
import re
import sys
from pathlib import Path

from summary import LANGUAGES, direction, read, update

REQUEST = ("another address, method, or number of requests", "other fields in the body or the query", "headers only")
FAILURE = ("more attempts", "fewer attempts", "longer wait", "limit removed", "shorter wait", "limit added")
MEANING = {
    REQUEST[0]: "A server that lacks the new address or operation refuses the call",
    REQUEST[1]: "A strict or older server may reject or ignore a field",
    REQUEST[2]: "Often harmless; login, checksum, and content type matter",
    "more attempts": "Calls survive short faults; load grows, errors come later",
    "a write is repeated": "Data may be written twice",
    "fewer attempts": "Less load; short faults now reach the caller",
    "waits longer or without a limit": "A silent service blocks the caller for longer",
    "waits less or gets a limit": "Protects the caller; slow answers can be cut off",
}


def request_class(whats):
    """whats: all counted request differences of one update, for example '0: header accept'"""
    parts = {re.sub(r"^\d+: ", "", what).split()[0] for what in whats}
    return REQUEST[0] if parts & {"path", "method", "number"} else REQUEST[1] if parts & {"body", "query"} else REQUEST[2]


def pilot_libraries():
    """The libraries of the pilot, which were chosen before the rules of this study."""
    with open("../data/versions_pilot.jsonl") as file:
        python = {("python", json.loads(line)["library"]) for line in file}
    with open("../languages/node/selection.csv") as file:
        return python | {("node", r["package"]) for r in csv.DictReader(file) if r["decision"] == "pilot"}


def waited(row):
    return [float(re.search(r"([\d.]+) s", row[side])[1]) for side in ("before", "after")]


def main():
    counts, updates = {k: {} for k in MEANING}, set()
    changed, headers_only, uncounted, small = set(), set(), set(), {30: set(), 50: set()}
    for language in LANGUAGES:
        rows, found = read(language)
        updates |= {(language, *update(r)) for r in rows}
        counted = [r for r in found if r["counted"] == "yes"]
        requests, failures = {}, {}
        for r in counted:
            group = requests if r["kind"] == "request" else failures
            group.setdefault(update(r), []).append(r)
        classes = {u: request_class([r["what"] for r in rs]) for u, rs in requests.items()}
        ways = {u: {direction(r) for r in rs} for u, rs in failures.items()}
        for name in REQUEST:
            counts[name][language] = sum(c == name for c in classes.values())
        for name, kinds in (("more attempts", {FAILURE[0]}), ("fewer attempts", {FAILURE[1]}), ("waits longer or without a limit", {FAILURE[2], FAILURE[3]}),
                            ("waits less or gets a limit", {FAILURE[4], FAILURE[5]})):
            counts[name][language] = sum(bool(w & kinds) for w in ways.values())
        with open(f"../data/duplicates_{language}.csv") as file:
            counts["a write is repeated"][language] = sum(r["change"] == "repeats now" for r in csv.DictReader(file))
        changed |= {(language, *u) for u in {*requests, *failures}}
        headers_only |= {(language, *u) for u, c in classes.items() if c == REQUEST[2] and u not in failures}
        uncounted |= {(language, *update(r)) for r in found if r["group"] in ("API version", "HTTP library", "bytes only")}
        for limit in small:  # changes that remain when a waiting limit must differ by more than this many percent
            for u in {*requests, *failures}:
                rest = [r for r in failures.get(u, []) if not r["what"].endswith("waiting limit") or abs(waited(r)[1] - waited(r)[0]) > limit / 100 * waited(r)[0]]
                if u in requests or rest:
                    small[limit].add((language, *u))
    with open("../data/consequences.csv", "w", newline="") as file:
        table = csv.writer(file)
        table.writerow(["change", *LANGUAGES, "all", "possible consequence"])
        table.writerows([name, *c.values(), sum(c.values()), MEANING[name]] for name, c in counts.items())
    percent = lambda group, of=updates: f"{100 * len(group) / len(of):.1f}"
    pilot = pilot_libraries()
    new = {u for u in updates if u[:2] not in pilot}
    numbers = {"nRuleHeadersOnly": len(headers_only), "nRuleNoHeadersPct": percent(changed - headers_only), "nRuleAllPct": percent(changed | uncounted),
               "nRuleThirtyPct": percent(small[30]), "nRuleFiftyPct": percent(small[50]),
               "nRuleNoPilotPct": percent(changed & new, new), "nRulePilot": len({u[:2] for u in updates - new})}
    for name, c in counts.items():
        print(f"{name:48}", c, sum(c.values()))
    print(len(changed), "of", len(updates), numbers)
    if len(sys.argv) > 1:
        lines = []
        for name, c in counts.items():
            title = "\\quad of these, repeats a write" if name == "a write is repeated" else name[0].upper() + name[1:]
            lines.append(" & ".join([title, str(sum(c.values())), MEANING[name]]) + "\\\\" + ("\\midrule" if name == REQUEST[2] else ""))
        Path(sys.argv[1], "table_consequences.tex").write_text("\n".join(lines) + "\n")
        numbers |= {"nMoreAttempts": sum(counts["more attempts"].values()), "nFewerAttempts": sum(counts["fewer attempts"].values()),
                    "nAnotherAddress": sum(counts[REQUEST[0]].values()), "nOtherFields": sum(counts[REQUEST[1]].values()), "nHeadersOnly": sum(counts[REQUEST[2]].values())}
        Path(sys.argv[1], "numbers_rules.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))


if __name__ == "__main__":
    main()
