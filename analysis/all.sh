#!/bin/bash
# Compute every table and number of the paper from the raw recordings. Usage: analysis/all.sh RAW [PAPER_FOLDER]
# RAW holds one folder per language (python, node, java, go) as in raw.zip on Zenodo. Takes about five minutes, needs only Python 3.10+ and no network.
set -e
raw=$(cd "$1" && pwd); mkdir -p "${2:-out}"; paper=$(cd "${2:-out}" && pwd); cd "$(dirname "$0")"
cp "$raw"/notes/notes_*.jsonl ../data/            # release notes and commit titles
one_language() {
  l=$1
  python3 transitions.py $l "$raw/$l"             # first look: which neighbours differ
  python3 confirm.py $l "$raw/$l/data"            # five repetitions on both sides
  python3 plan_bisect.py $l "$raw/$l/data" 9      # the exact release; plans nothing new when all rounds are there
  rm -f ../data/bisect9_${l}_*
  python3 duplicates.py $l "$raw/$l/data"
  python3 again.py $l "$raw/$l/data" runtime
  python3 check_rich.py $l "$raw/$l/data"          # longer error texts
  (cd .. && python3 real/compare.py $l "$raw/$l")
  python3 visibility_units.py $l
  python3 visibility_code.py $l
}
for l in python node java go; do one_language $l & done
for job in $(jobs -p); do wait $job; done            # stops here if one of them failed
for l in python node; do python3 origin.py $l "$raw/$l/data"; done
python3 explicit.py "$raw" "$paper"                  # a time limit and a number of retries in the code
python3 visibility_final.py python node java go
python3 undone.py                                    # changes that the library takes back later
python3 pairs_summary.py "$raw"
python3 own_code.py                                  # the projects' own code against the server
python3 practices_summary.py
python3 pilot_summary.py "$raw/pilot"
python3 reveal.py "$raw"
python3 check_test.py "$raw"                         # blind test of the simple check
python3 https_repeat.py "$raw" "$paper"               # the same over HTTPS
python3 described_check.py "$raw"                    # changes described by the maintainers
python3 interfaces_summary.py "$paper"               # what a comparison of interfaces would show
python3 version_counts.py "$raw"
python3 publishers.py                                # shares when whole companies are drawn again
python3 summary.py "$paper"
python3 build_summary.py "$paper"                   # the test in the build of real projects
python3 project_check.py "$paper"                   # the comparison on the same projects, fresh runs
python3 general_clients.py "$paper"                 # share with and without general HTTP clients
(cd ../selection && python3 by_words.py "$paper")    # libraries chosen by fixed words alone
python3 consequences.py "$paper"                    # kinds of changes, and the main share under other rules
# python3 level_model.py "$paper"                   # regression; needs: pip install pandas statsmodels
python3 paper_numbers.py "$paper"
python3 check_numbers.py "$paper"                    # stops if sums disagree
