"""Do major updates change the communication more often, when updates of one library or company are not independent?

Usage: python level_model.py [PAPER_FOLDER]     Needs pandas and statsmodels (pip install pandas statsmodels); everything else runs without them.
Input: ../data/LANGUAGE_{transitions,confirmed}.csv, publishers.csv     Output: numbers_model.tex in the paper folder
Added after the results of RQ1 were known (protocol/CHANGES.md on Zenodo).
"""
import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.discrete.conditional_models import ConditionalLogit

from summary import LANGUAGES, level, read, update

with open("../data/publishers.csv") as file:
    company = {(r["language"], r["library"]): r["publisher"] for r in csv.DictReader(file)}
rows = {}
for language in LANGUAGES:
    updates, found = read(language)
    changed = {update(r) for r in found if r["counted"] == "yes"}
    for r in updates:
        rows[language, *update(r)] = (language, language + " " + r["library"], company[language, r["library"]], level(r), r["date"], int(update(r) in changed))
data = pd.DataFrame(rows.values(), columns=["language", "library", "company", "level", "date", "changed"])
data["date"] = pd.to_datetime(data["date"])
data = data.sort_values(["library", "date"])
days = data.groupby("library")["date"].diff().dt.days
data["year"] = data["date"].dt.year - 2023
data["time"] = np.log1p(days.clip(lower=0).fillna(days.median()))  # time since the previous version

numbers = {}
model = "changed ~ C(level, Treatment('minor')) + C(language) + year + time"
for name, group in (("Library", "library"), ("Company", "company")):
    fit = smf.gee(model, group, data.sort_values(group), family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
    row = "C(level, Treatment('minor'))[T.major]"
    numbers["nOdds" + name] = np.exp([fit.params[row], *fit.conf_int().loc[row]])
# Compare only updates of the same library with each other.
columns = np.column_stack([data["level"] == "major", data["level"] == "0.x", data["time"], data["year"]]).astype(float)
fit = ConditionalLogit(data["changed"].values, columns, groups=data["library"].values).fit(disp=0)
numbers["nOddsWithin"] = np.exp([fit.params[0], *fit.conf_int()[0]])
for name, (odds, low, high) in numbers.items():
    print(f"{name}: odds ratio {odds:.1f} ({low:.1f}-{high:.1f})")
if len(sys.argv) > 1:
    Path(sys.argv[1], "numbers_model.tex").write_text("".join(
        f"\\newcommand{{\\{name}}}{{{odds:.1f}}}\n\\newcommand{{\\{name}CI}}{{{low:.1f}--{high:.1f}}}\n" for name, (odds, low, high) in numbers.items()))
