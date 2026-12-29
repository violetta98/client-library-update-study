"""Count the versions that we tried and those in which at least one operation could be measured.

Usage: python3 version_counts.py RESULTS     Output: ../data/version_counts.csv
"""
import csv
import sys

from transitions import load, measurable

with open("../data/version_counts.csv", "w", newline="") as f:
    table = csv.writer(f)
    table.writerow(("language", "tried", "measured"))
    for language in ("python", "node", "java", "go"):
        data, _ = load(language, f"{sys.argv[1]}/{language}")
        versions = [operations for library in data.values() for operations in library.values()]
        table.writerow((language, len(versions), sum(any(measurable(c) for c in v.values()) for v in versions)))
