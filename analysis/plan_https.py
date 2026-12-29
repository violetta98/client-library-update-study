"""Draw 15 counted and 15 other updates per language from the blind sample, to repeat them over HTTPS.

Usage: python3 plan_https.py     Output: ../data/https_LANGUAGE_versions.jsonl, https_sample.csv
"""
import csv
import json
import random

from transitions import excluded

with open("../data/check_sample.csv") as file:
    updates = [u for u in csv.DictReader(file) if u["library"] not in excluded(u["language"]) and u["library"] != "redis"]
sample = []
for language in ("python", "node", "java", "go"):
    for counted in "10":
        group = [u for u in updates if (u["language"], u["counted"]) == (language, counted)]
        sample += random.Random(f"20261228 https {language} {counted}").sample(group, 15)
    sides = {(u["library"], u[side]) for u in sample if u["language"] == language for side in ("old", "new")}
    with open(f"../data/check_{language}_versions.jsonl") as file:
        versions = [v for v in map(json.loads, file) if (v["library"], v["version"]) in sides]
    with open(f"../data/https_{language}_versions.jsonl", "w") as file:
        file.writelines(json.dumps(v) + "\n" for v in versions)
    print(language, len(versions), "versions of", len(sides))
with open("../data/https_sample.csv", "w", newline="") as file:
    table = csv.DictWriter(file, sample[0])
    table.writeheader()
    table.writerows(sample)
