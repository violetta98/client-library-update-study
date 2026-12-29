#!/bin/bash
# All pairs of the pilot. Needs Docker. Usage: projects/pilot/run_all.sh OUTPUT_FOLDER
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; out=$(cd "$1" && pwd)
docker build -q -t client-update-pilot "$here" || exit 1
docker volume create pilot-pairs > /dev/null
box() { docker run --rm --cpus 2 --memory 6g -v pilot-pairs:/srv -v "$here":/code:ro -v "$out":/out -w /code "$@"; }
box client-update-pilot python build.py | tee "$out/build.log"
for pair in $(cd "$here" && python3 -c "from pairs import PAIRS; print(*PAIRS)"); do
  for side in old new; do
    for run in 1 2 3; do box --network none client-update-pilot python run_tests.py $pair $side $run; done
    for run in 1 2 3 4 5; do
      box --network none -e AWS_ACCESS_KEY_ID=x -e AWS_SECRET_ACCESS_KEY=y -e AWS_DEFAULT_REGION=us-east-1 client-update-pilot \
        timeout 120 /srv/$pair/$side/bin/python call_project.py $pair 2> "$out/$pair.$side.err" | sed -n "s/^RESULT //p" >> "$out/$pair.$side.calls"
    done
  done
  box --network none client-update-pilot python run_tests.py $pair old broken break
done
