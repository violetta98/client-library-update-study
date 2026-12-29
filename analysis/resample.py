"""Intervals that respect that releases of one library belong together: draw whole libraries again, 10,000 times.

Usage: python resample.py
"""
import collections
import csv
import random

from summary import level, update

LANGUAGES = ("python", "node", "java", "go")


def interval(groups, times=10000):
    """groups: one (changed, all) pair per library."""
    draw, shares = random.Random(20261228), []
    for _ in range(times):
        sample = draw.choices(groups, k=len(groups))
        shares.append(sum(a for a, _ in sample) / sum(n for _, n in sample))
    shares.sort()
    return shares[int(0.025 * times)], shares[int(0.975 * times)]


def changed_updates():
    groups = {}
    for language in LANGUAGES:
        changed = collections.defaultdict(set)
        for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
            if r["counted"] == "yes":
                changed[r["library"]].add((r["old"], r["new"]))
        total = collections.defaultdict(set)
        for r in csv.DictReader(open(f"../data/{language}_transitions.csv")):
            total[r["library"]].add((r["old"], r["new"]))
        for library, updates in total.items():
            groups[language, library] = (len(changed[library] & updates), len(updates))
    return groups


def by_library(cases):
    """Interval for a share of cases, given as (library, yes or no)."""
    groups = collections.defaultdict(lambda: [0, 0])
    for library, yes in cases:
        groups[library][0] += yes
        groups[library][1] += 1
    return interval(list(groups.values()))


def read_by_author():
    """The cases of the study that the author read: the case and the last answer."""
    with open("../data/author_check_notes.csv") as file:
        answers = {r["id"]: r["author again"] or r["author"] for r in csv.DictReader(file)}
    cases = [r for language in LANGUAGES for r in csv.DictReader(open(f"../data/visibility_final_{language}.csv"))]
    return [(r, answers[r["id"]]) for r in cases if r["id"] in answers]


def named_cases():
    groups = collections.defaultdict(lambda: [0, 0])
    for language in LANGUAGES:
        for r in csv.DictReader(open(f"../data/visibility_final_{language}.csv")):
            groups[language, r["library"]][0] += r["notes"] == "clear"
            groups[language, r["library"]][1] += 1
    return groups


def by_level():
    """Per library: for each version level how many updates changed something, and how many there are."""
    groups = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for language in LANGUAGES:
        with open(f"../data/{language}_confirmed.csv") as file:
            changed = {update(r) for r in csv.DictReader(file) if r["counted"] == "yes"}
        with open(f"../data/{language}_transitions.csv") as file:
            levels = {update(r): level(r) for r in csv.DictReader(file)}
        for u, name in levels.items():
            groups[language, u[0]][name][0] += u in changed
            groups[language, u[0]][name][1] += 1
    return list(groups.values())


def share(groups, name):
    changed, total = (sum(g[name][i] for g in groups) for i in (0, 1))
    return changed / total


def major_to_minor(groups, times=5000):
    """How many times more often do major updates change something than minor ones? With an interval over libraries."""
    draw = random.Random(20261228)
    ratio = lambda sample: share(sample, "major") / share(sample, "minor")
    ratios = sorted(ratio(draw.choices(groups, k=len(groups))) for _ in range(times))
    return ratio(groups), ratios[int(0.025 * times)], ratios[int(0.975 * times)]


if __name__ == "__main__":
    for name, groups in (("changed updates", changed_updates()), ("cases named in the notes", named_cases())):
        print(name, sum(a for a, _ in groups.values()), "of", sum(n for _, n in groups.values()), "%.3f - %.3f" % interval(list(groups.values())))
