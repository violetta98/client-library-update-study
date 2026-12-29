"""Draw the projects whose own code is run against the test server: ten tested projects per language, at random.

Usage: python3 plan_own_code.py     Input: ../data/pairs.csv. Output: ../data/own_code_sample.csv
"""
import csv
import random

rows = [r for r in csv.DictReader(open("../data/pairs.csv")) if r["status"] == "tested"]
fields = ["language", "repository", "commit", "root", "library", "old", "new", "stable", "noticed"]
with open("../data/own_code_sample.csv", "w", newline="") as f:
    table = csv.DictWriter(f, fields, extrasaction="ignore")
    table.writeheader()
    for language in ("python", "node", "java", "go"):
        mine = sorted((r for r in rows if r["language"] == language), key=lambda r: (r["repository"], r["library"], r["new"]))
        table.writerows(random.Random(20261228).sample(mine, 10))
