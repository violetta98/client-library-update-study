"""Collect the numbers and table rows that the paper uses in one file.

Usage: python paper_file.py OUT PAPER          write PAPER/numbers.tex for the commands that PAPER/main.tex uses
       python paper_file.py OUT PAPER check    compare the commands of PAPER/numbers.tex with OUT and stop at a difference
OUT is the folder in which all.sh has written its results.
"""
import re
import sys
from pathlib import Path

TABLES = {"tableUpdates": "table_rq1.tex", "tableKinds": "table_consequences.tex", "tableTests": "table_tests.tex"}


def commands(text):
    return dict(re.findall(r"(?s)\\newcommand\{\\(\w+)\}\{(.*?)\}\n(?=\\|%|\Z)", text))


def main():
    out, paper = Path(sys.argv[1]), Path(sys.argv[2])
    found = {}
    for path in sorted(out.glob("numbers_*.tex")):
        found |= commands(path.read_text())
    found |= {name: (out / file).read_text().strip() for name, file in TABLES.items()}
    if sys.argv[3:] == ["check"]:
        stored = commands((paper / "numbers.tex").read_text())
        different = [name for name, value in stored.items() if found.get(name) != value]
        for name in different:
            print(f"different: {name}: paper {stored[name]}, now {found.get(name)}")
        print(len(stored) - len(different), "of", len(stored), "numbers and tables are the same as in the paper")
        sys.exit(bool(different))
    used = sorted(set(re.findall(r"\\(n[A-Z]\w*|table[A-Z]\w*)", (paper / "main.tex").read_text())))
    missing = [name for name in used if name not in found]
    if missing:
        sys.exit(f"not computed: {missing}")
    lines = "".join(f"\\newcommand{{\\{name}}}{{{found[name]}}}\n" for name in used)
    (paper / "numbers.tex").write_text("% Written by analysis/paper_file.py\n" + lines)
    print(len(used), "numbers and tables")


if __name__ == "__main__":
    main()
