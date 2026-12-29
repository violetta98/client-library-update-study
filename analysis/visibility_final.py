"""Compare the two first codings and the rules, and join the settled answers.

Usage: python visibility_final.py LANGUAGE...
Input: ../data/visibility_{a,b,rules,settled}_LANGUAGE.csv     (settled: id,notes,commits,real,reason - for cases where the codings differ or where the full text shows more)
Output: ../data/visibility_final_LANGUAGE.csv, the agreement, and the cases that still have to be settled.
"""
import csv
import os
import sys
from collections import Counter

RULES = {"found": "clear", "mentioned": "hint", "not found": "none", "no notes": "no notes"}


def read(kind, language):
    path = f"../data/visibility_{kind}_{language}.csv"
    return {r["id"]: r for r in csv.DictReader(open(path))} if os.path.exists(path) else {}


def kappa(pairs):
    n = len(pairs)
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    same, chance = sum(x == y for x, y in pairs) / n, sum(a[k] * b[k] for k in a) / n ** 2
    return same, (same - chance) / (1 - chance) if chance < 1 else 1.0


def agreement(languages):
    everything, missing = {"notes": [], "commits": [], "any trace in the notes": [], "real": [], "rules": []}, []
    for language in languages:
        a, b, rules, settled = (read(k, language) for k in ("a", "b", "rules", "settled"))
        units = {r["id"]: r for r in csv.DictReader(open(f"../data/visibility_{language}.csv"))}
        rows = []
        for key, unit in units.items():
            row = dict(unit)
            for field in ("notes", "commits", "real"):
                x, y = a[key][field], b[key][field]
                if unit["kind"] == "request" or field != "real":
                    everything[field].append((x, y))
                row[field] = settled.get(key, {}).get(field) or (x if x == y else "")
                if not row[field] and (x or y):
                    missing.append((key, field, x, y))
            everything["any trace in the notes"].append(tuple(v[key]["notes"] in ("clear", "hint") for v in (a, b)))
            row["reason"] = settled.get(key, {}).get("reason") or a[key]["quote"]
            everything["rules"].append((RULES[rules[key]["notes"]], row["notes"]))
            rows.append(row)
        with open(f"../data/visibility_final_{language}.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, rows[0])
            writer.writeheader()
            writer.writerows(rows)
    return everything, missing


def main():
    everything, missing = agreement(sys.argv[1:])
    for name, pairs in everything.items():
        same, k = kappa(pairs)
        print(f"{name:26} n={len(pairs):4} agreement {same:.2f} kappa {k:.2f}")
    print(len({m[0] for m in missing}), "cases to settle")
    for m in missing:
        print("  ", *m)


if __name__ == "__main__":
    main()
