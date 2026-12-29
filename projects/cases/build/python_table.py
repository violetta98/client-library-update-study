"""Summarise the saved runs of each Python project. Usage: python3 python_table.py FOLDER (aws_results/python/build)"""
import csv
import json
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path


def text(path):
    """What the test printed, without the messages of Python that follow a program ended by the time limit."""
    lines = path.read_text().strip().splitlines() if path.exists() else []
    return lines[0] if lines and lines[0].startswith("The program sent no request") else "\n".join(lines)


def tests(path):
    """Passed, failed (with errors), skipped; and the names of those that did not pass."""
    if not path.exists():
        return None
    kinds = {"passed": 0, "failed": 0, "skipped": 0}
    failed = set()
    for case in ElementTree.parse(path).iter("testcase"):
        tags = {child.tag for child in case}
        kind = "failed" if tags & {"failure", "error"} else "skipped" if "skipped" in tags else "passed"
        kinds[kind] += 1
        if kind == "failed":
            failed.add(f"{case.get('classname')}::{case.get('name')}")
    return kinds, failed


def short(run):
    return f"{run['attempts']}x" + ("cut off" if run["censored"] else f"{run['block_s']}s") + ("" if run["error"] or run["censored"] else " ok")


def main():
    for folder in sorted(p for p in Path(sys.argv[1]).iterdir() if (p / "runs.csv").exists()):
        runs = {r["run"]: r for r in csv.DictReader(open(folder / "runs.csv"))}
        print("=====", folder.name)
        for name in ("record_plain", "record_limits", "record_quiet"):
            if name in runs:
                print(name, "exit", runs[name]["exit code"])
        for letter in "abcdqs":
            mine = [runs[f"{letter}{i}"] for i in range(1, 6) if f"{letter}{i}" in runs]
            if mine:
                seconds = [r["seconds with the start of the container"] for r in mine]
                print(f"({letter}) passed {sum(r['exit code'] == '0' for r in mine)}/{len(mine)}, exit codes {[r['exit code'] for r in mine]}, seconds {seconds}")
                for reason in sorted({text(folder / f"{r['run']}.txt") for r in mine}):
                    times = sum(text(folder / f"{r['run']}.txt") == reason for r in mine)
                    print(f"    {times}x " + reason[-900:].replace("\n", "\n       "))
                saved = folder / f"{letter}1.json"
                if saved.exists():
                    print("    first run:", {k: short(v) for k, v in json.loads(saved.read_text()).items() if k != "ok"})
        for name in ("check_plain", "check_limits"):
            if name in runs:
                print(name, "exit", runs[name]["exit code"], "|", text(folder / f"{name}.txt").replace("\n", "\n    "))
        before, after = tests(folder / "tests_plain.xml"), tests(folder / "tests_limits.xml")
        if before and after:
            print("tests before", before[0], "after", after[0], "newly failed", sorted(after[1] - before[1])[:10], "no longer failed", sorted(before[1] - after[1])[:10])


if __name__ == "__main__":
    main()
