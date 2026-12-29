"""Summarise the test in the build of real projects (projects/cases/build/LANG_results.csv).

Usage: python build_summary.py [FOLDER OF THE PAPER]
"""
import csv
import sys
from pathlib import Path
from statistics import median

from summary import wilson

HERE = Path(__file__).parent


own = {r["repository"]: r for r in csv.DictReader(open(HERE.parent / "data/own_code.csv"))}


def table(corrected):
    """The seven Python projects were repeated with the corrected tool; the other languages had no slow start."""
    rows = []
    for language in ("python", "node", "java", "go"):
        name = f"{language}_results{'_tool2' if corrected and language == 'python' else ''}.csv"
        rows += csv.DictReader(open(HERE.parent / "projects/cases/build" / name))
    return [r for r in rows if r["repository"] in own and own[r["repository"]]["outcome"] != "left out"]


first = [r for r in table(False) if r["b_pass"] == "5/5"]
rows = table(True)
green = [r for r in rows if r["b_pass"] == "5/5"]              # with limits the old version passes
caught = [r for r in green if r["c_pass"] == "0/5"]            # ... and the new one does not
passes = [r for r in green if r["c_pass"] == "5/5"]
unlimited = [r for r in rows if r["a_pass"] == "5/5"]          # green without any limit
quiet = [r for r in green if r["quiet_pass"].endswith("/5")]   # an update of the library that changed nothing
quiet_red = [r for r in quiet if r["quiet_pass"] != "5/5"]
for name, part in (("green before", green), ("caught", caught), ("passes after", passes), ("not usable", [r for r in rows if r not in green]),
                   ("green without limits", unlimited), ("red for an unchanged update", quiet_red)):
    print(f"{name}: {len(part)} of {len(rows)}:", ", ".join(r["repository"] for r in part))
print("neither:", [r["repository"] for r in green if r not in caught + passes])


# RQ1 does not count a request that differs only in the version of the service interface (schedula, "both"): only its behaviour under failure counts.
of_request = [r for r in rows if own[r["repository"]]["part"] == "request"]
of_failure = [r for r in rows if own[r["repository"]]["part"] in ("failure", "both")]
for name, part in (("request changed", of_request), ("only the behaviour under failure changed", of_failure)):
    print(f"{name}: {len(part)}, caught {sum(r in caught for r in part)}, passes {sum(r in passes for r in part)}, no usable test {sum(r not in green for r in part)}")


def numbers(key):
    return [float(r[key]) for r in green]


values = {"nBuildFirstGreen": len(first), "nBuildFirstCaught": sum(r["c_pass"] == "0/5" for r in first),
          "nBuild": len(rows), "nBuildGreen": len(green), "nBuildCaught": len(caught), "nBuildPasses": len(passes),
          "nBuildNot": len(rows) - len(green), "nBuildUnlimited": len(unlimited), "nBuildQuiet": len(quiet), "nBuildQuietRed": len(quiet_red),
          "nBuildCaughtCI": "--".join(f"{100 * x:.0f}" for x in wilson(len(caught), len(rows))),
          "nBuildRequest": len(of_request), "nBuildRequestCaught": sum(r in caught for r in of_request),
          "nBuildFailure": len(of_failure), "nBuildFailureGreen": sum(r in green for r in of_failure), "nBuildFailurePasses": sum(r in passes for r in of_failure),
          "nBuildSame": len(rows) - len(of_request) - len(of_failure),
          "nBuildSamePasses": sum(r in passes for r in rows if r not in of_request + of_failure),
          "nBuildHeaderOnly": sum("header" in r["c_reasons"] and "body" not in r["c_reasons"] for r in caught if r in of_request)}
for name, key in (("Patch", "patch_lines"), ("Program", "program_lines"), ("Seconds", "seconds_rules_old")):
    values |= {f"nBuild{name}": f"{median(numbers(key)):g}", f"nBuild{name}Min": f"{min(numbers(key)):.0f}", f"nBuild{name}Max": f"{max(numbers(key)):.0f}"}
print(values)
if len(sys.argv) > 1:
    text = "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in values.items())
    (Path(sys.argv[1]) / "numbers_build.tex").write_text("% Written by analysis/build_summary.py\n" + text)
