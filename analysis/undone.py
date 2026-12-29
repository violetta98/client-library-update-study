"""Which changes of the number of attempts or the waiting time does the same library undo in a later release?

A change counts as undone when a later confirmed change of the same call under the same fault goes in the opposite direction
and ends within 20% of the value before the first change. This analysis was added after we had seen the results of RQ1.
Usage: python3 undone.py     Output: ../data/undone.csv
"""
import collections
import csv
import datetime
import statistics

from summary import update, wilson


def middle(text, what):
    """The value that changed: the median number of attempts, or the seconds of waiting if the time limit changed.

    "1 1 1 1 1 attempts; 8.02 s" gives 1 or 8.02; "None s" means that the client waits without a limit.
    """
    attempts, seconds = text.split("attempts;")
    if "limit" in what:
        value = seconds.replace("s", "").strip()
        return float("inf") if value == "None" else float(value)
    return statistics.median(float(n) for n in attempts.split())


def back(before, after, start, end):
    """Does the later change go in the opposite direction and end near the value before the first one?"""
    if (after > before) == (end > start) or after == before or end == start:
        return False
    if float("inf") in (before, end):
        return end == before
    return abs(end - before) <= 0.2 * max(before, 1)


def main():
    calls, updates = collections.defaultdict(list), set()
    for language in ("python", "node", "java", "go"):
        with open(f"../data/{language}_transitions.csv") as f:
            dates = {update(r): r["date"] for r in csv.DictReader(f)}
        with open(f"../data/{language}_confirmed.csv") as f:
            for r in csv.DictReader(f):
                if r["counted"] == "yes" and r["kind"] == "failure":
                    updates.add((language, r["library"], r["old"], r["new"]))
                    calls[language, r["library"], r["operation"], "stall: time limit" if "limit" in r["what"] else r["what"]].append(
                        (dates[update(r)], r["old"], r["new"], middle(r["before"], r["what"]), middle(r["after"], r["what"])))
    undone = {}
    for (language, library, operation, what), changes in calls.items():
        changes = sorted(changes)
        for i, (date, old, new, before, after) in enumerate(changes):
            for later, _, version, start, end in changes[i + 1:]:
                if back(before, after, start, end):
                    days = (datetime.date.fromisoformat(later[:10]) - datetime.date.fromisoformat(date[:10])).days
                    undone.setdefault((language, library, old, new), [version, days, operation, what, before, after, end])
                    break
    with open("../data/undone.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow("language library old new undone_in days operation what before after end".split())
        table.writerows([*key, *value] for key, value in sorted(undone.items()))
    days = [v[1] for v in undone.values()]
    print(f"{len(undone)} of {len(updates)} updates {[round(100 * x, 1) for x in wilson(len(undone), len(updates))]}, "
          f"{len({k[:2] for k in undone})} of {len({u[:2] for u in updates})} libraries, median {statistics.median(days)} days")


if __name__ == "__main__":
    main()
