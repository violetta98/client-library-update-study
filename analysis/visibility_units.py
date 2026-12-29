"""List what a software engineer would have to learn from the notes: one row per release and kind of change.

Kinds: attempts (more or fewer), waiting limit (longer, shorter, added, removed), request (which parts changed).
Usage: python visibility_units.py LANGUAGE      Output: ../data/visibility_LANGUAGE.csv
"""
import collections
import csv
import os
import re
import sys


def numbers(text):
    return sorted(float(x) for x in re.findall(r"[\d.]+", text.split("attempts")[0]))


def differing(before, after):
    """Two long bodies without the parts that they share at the start and at the end."""
    if "None" in (before, after):
        return before, after
    start = len(os.path.commonprefix([before, after]))
    end = len(os.path.commonprefix([before[start:][::-1], after[start:][::-1]]))
    start = max(0, start - 15)
    return before[start:len(before) - end + 15 if end > 15 else None], after[start:len(after) - end + 15 if end > 15 else None]


def main():
    language = sys.argv[1]
    confirmed = collections.defaultdict(list)
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        if row["status"] == "confirmed" and row["counted"] == "yes":
            fault = "ok" if row["kind"] == "request" else row["what"].split(":")[0]
            confirmed[row["library"], row["old"], row["new"], row["operation"], fault].append(row)
    units = collections.defaultdict(lambda: collections.defaultdict(set))
    for exact in csv.DictReader(open(f"../data/{language}_exact.csv")):
        if exact["still_open"] != "0":
            continue
        for row in confirmed[exact["library"], exact["old"], exact["new"], exact["operation"], exact["fault"]]:
            key = (exact["library"], exact["last_old"], exact["first_new"], exact["date"])
            name = f"{exact['operation']} {exact['fault']}"
            if exact["fault"] == "ok":
                part = re.sub(r"^\d+: ", "", row["what"])
                before, after = differing(row["before"], row["after"]) if part == "body meaning" else (row["before"], row["after"])
                units[key]["request"].add(f"{part}: {before[:80]} => {after[:80]}")
            elif "limit" in row["what"]:
                before, after = (re.search(r"([\d.]+|None) s", row[k])[1] for k in ("before", "after"))
                change = "removed" if after == "None" else "added" if before == "None" else "longer" if float(after) > float(before) else "shorter"
                units[key]["waiting limit"].add(f"{change}: {before} s => {after} s ({name})")
            elif "attempts" in row["what"] or numbers(row["before"]) != numbers(row["after"]):
                before, after = (sum(numbers(row[k])) for k in ("before", "after"))
                units[key]["attempts"].add(f"{'more' if after > before else 'fewer'}: {row['before'].split(' ')[0]} => {row['after'].split(' ')[0]} ({name})")
            else:
                units[key]["outcome"].add(f"{name}: {row['before'][:90]} => {row['after'][:90]}")
    known, last = {}, 0
    if os.path.exists(f"../data/visibility_numbers_{language}.csv"):
        with open(f"../data/visibility_numbers_{language}.csv") as file:
            known = {(r["library"], r["old"], r["new"], r["kind"]): r["id"] for r in csv.DictReader(file)}
        last = max(int(i.rsplit("-", 1)[1]) for i in known.values())
    rows = []
    for (library, old, new, date), kinds in sorted(units.items()):
        for kind, details in sorted(kinds.items()):
            # A case keeps its number when the plan is computed again; a new case gets the next free number.
            if (library, old, new, kind) not in known:
                last += 1
                known[library, old, new, kind] = f"{language}-{last:03d}"
            rows.append([known[library, old, new, kind], library, old, new, date, kind, " | ".join(sorted(details, key=lambda d: (not d.startswith(("number of", "method", "path")), d))[:12])])
    with open(f"../data/visibility_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["id", "library", "old", "new", "date", "kind", "change"], *rows])
    with open(f"../data/visibility_numbers_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["id", "library", "old", "new", "kind"], *([i, *key] for key, i in sorted(known.items(), key=lambda x: x[1]))])
    print(language, len(units), "releases", len(rows), "units", dict(collections.Counter(r[5] for r in rows)))


if __name__ == "__main__":
    main()
