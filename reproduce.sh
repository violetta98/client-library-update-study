#!/bin/bash
# Compute the results again and compare them with the paper. Usage: bash reproduce.sh RAW [OUT]
# RAW is the unpacked raw.zip. OUT gets the tables, the numbers, and the figures. Needs Python 3.10+; no network after pip.
set -e
raw=$(cd "$1" && pwd); mkdir -p "${2:-out}"; out=$(cd "${2:-out}" && pwd); cd "$(dirname "$0")"
echo "Computing, about ten minutes. Details: $out/log.txt"
python3 -m venv "$out/env" && "$out/env/bin/pip" install -q --disable-pip-version-check -r figures/requirements.txt pandas statsmodels
bash analysis/all.sh "$raw" "$out" > "$out/log.txt" 2>&1 || { tail -5 "$out/log.txt"; exit 1; }
(cd analysis && "$out/env/bin/python" level_model.py "$out") >> "$out/log.txt" 2>&1
(cd figures && "$out/env/bin/python" make_figures.py "$out/figures") >> "$out/log.txt" 2>&1
echo "Figures: $out/figures"
python3 analysis/paper_file.py "$out" paper check
