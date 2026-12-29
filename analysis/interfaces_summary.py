"""How often does a comparison of public interfaces warn, for changed and for other updates of the sample?

Usage: python3 interfaces_summary.py [PAPER_FOLDER]     Input: ../data/interfaces_LANGUAGE.jsonl     Output: numbers_interfaces.tex
"""
import json
import sys
from pathlib import Path

from summary import wilson
from transitions import excluded

rows = [r for language in ("python", "java", "go") for r in map(json.loads, open(f"../data/interfaces_{language}.jsonl")) if r["library"] not in excluded(language)]
numbers = {"nFaceUnread": sum("problem" in r for r in rows)}
for name, counted in (("Changed", "1"), ("Other", "0")):
    part = [r for r in rows if r["counted"] == counted and "problem" not in r]
    for key, field in (("", "reported"), ("Subject", "subject")):
        k, n = sum(bool(r[field]) for r in part), len(part)
        low, high = wilson(k, n)
        numbers.update({f"nFace{name}{key}": k, f"nFace{name}{key}Of": n, f"nFace{name}{key}Pct": f"{100 * k / n:.0f}", f"nFace{name}{key}CI": f"{100 * low:.0f}--{100 * high:.0f}"})
print(numbers)
if len(sys.argv) > 1:
    Path(sys.argv[1], "numbers_interfaces.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))
