"""Count how the projects that were read protect themselves. Only projects whose code really uses the library count.

Usage: python practices_summary.py       Output: ../data/practices_summary.csv
"""
import csv
import json

from archived import archived, current_names
from summary import LANGUAGES, wilson
from transitions import excluded

QUESTIONS = {
    "sets a time limit near the call": lambda r: bool(r["sets_limit"]),
    "sets retries near the call": lambda r: bool(r["sets_retries"]),
    "sets both": lambda r: bool(r["sets_limit"] and r["sets_retries"]),
    "sets neither": lambda r: not r["sets_limit"] and not r["sets_retries"],
    "has a test of a network failure near the call": lambda r: bool(r["tests_failure_near"]),
    "sets neither and has no such test": lambda r: not r["sets_limit"] and not r["sets_retries"] and not r["tests_failure_near"],
    "fixed version or lock file": lambda r: r["rule"] == "fixed" or bool(r["lock"]),
    "update bot": lambda r: bool(r["bots"]),
    "update bot, no such test": lambda r: bool(r["bots"]) and not r["tests_failure_near"],
}


def projects_read(language):
    """The projects of a language, each repository once, without archived ones."""
    names, closed, found = current_names(), archived(), {}
    with open(f"../data/practices_{language}.jsonl") as file:
        for r in map(json.loads, file):
            name = r["repository"].lower()
            if name not in closed and r["library"] not in excluded(language):
                found.setdefault(names.get(name, name), r)
    return list(found.values())


def main():
    rows, pooled = [], []
    for language, title in LANGUAGES.items():
        records = projects_read(language)
        used = [r for r in records if r.get("files_using")]
        pooled += used
        print(title, len(records), "read,", len(used), "use the library in their code,", len({r["library"] for r in used}), "libraries")
        rows += [[title, q, sum(map(f, used)), len(used)] for q, f in QUESTIONS.items()]
    rows += [["All", q, sum(map(f, pooled)), len(pooled)] for q, f in QUESTIONS.items()]
    with open("../data/practices_summary.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["language", "question", "projects", "of", "percent", "low", "high"])
        for language, question, k, n in rows:
            low, high = wilson(k, n)
            writer.writerow([language, question, k, n, round(100 * k / n, 1), round(100 * low, 1), round(100 * high, 1)])
            print(f"{language:8}{question:48}{k:5}/{n:<5}{100 * k / n:5.1f}%")


if __name__ == "__main__":
    main()
