"""Additional numbers of the journal article, computed from the published data.

Usage: python3 extra_numbers.py     Output: extra_numbers.tex in this folder
"""
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
LANGUAGES = ("python", "node", "java", "go")


def rows(name):
    with open(DATA / name) as file:
        return list(csv.DictReader(file))


# Differential test: how often is a change found that alters only the failure behavior, and how often a changed request?
groups = {}
for language in LANGUAGES:
    for r in rows(f"{language}_confirmed.csv"):
        if r["counted"] == "yes":
            groups.setdefault((language, r["library"], r["old"], r["new"]), set()).add(r["group"])
sample = [(groups[r["language"], r["library"], r["old"], r["new"]], r["known change found"] == "1") for r in rows("check_test.csv") if r["counted"] == "1" and r["measured"] == "1"]
failure = [found for kinds, found in sample if kinds == {"failure"}]
request = [found for kinds, found in sample if kinds != {"failure"}]
# Repeated writes: HTTP PUT is idempotent by definition.
repeats = [r for language in LANGUAGES for r in rows(f"duplicates_{language}.csv") if r["change"] == "repeats now"]
# Explicit configuration under silence, and writes that are sent again after a lost reply.
cells = [r for r in rows("explicit.csv") if "not measured" not in (r["two retries differs"], r["no retries differs"])]
silence = [r for r in cells if r["fault"] == "stall" and r["default differs"]]
writes = [r for r in cells if r["fault"] == "once_reset" and r["operation"] == "write"]
numbers = {
    "nTestFailureOnly": sum(failure), "nTestFailureOnlyOf": len(failure), "nTestRequest": sum(request), "nTestRequestOf": len(request),
    "nRepeatsPut": sum(r["method"] == "PUT" for r in repeats), "nRepeatsNoKey": sum(not r["same_key"] for r in repeats),
    "nSilenceBounded": sum(r["two retries bounded"] == "1" for r in silence), "nSilenceBoundedOf": len(silence),
    "nWritesWork": sum(r["two retries works"] == "1" for r in writes), "nWritesOf": len(writes),
    "nWritesTwice": sum(float(r["two retries new"].split(" /")[0]) >= 2 for r in writes),
}
# Test suites that connect to a server: the sum of the last column of the table in the study.
table = re.search(r"\\tableTests\}\{(.*?)\}", (HERE.parent.parent / "paper/numbers.tex").read_text(), re.S)[1]
numbers["nConnecting"] = sum(int(line.rstrip("\\").split("&")[-1]) for line in table.splitlines())
(HERE / "extra_numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()))
print(numbers)
