#!/bin/bash
# The build test of one Node.js project, on the machine that has the volumes: node_run.sh PROJECT STATE     (TRY=old: only a first try with this side)
# Volumes: build-PROJECT (as installed), build-PROJECT-limits (with the patch), build-PROJECT-quiet-limits (patch, earlier pair of releases)
# Extra runs: VOLUME names another volume, PROGRAM another program, STATE is then a free name.
here=$(cd "$(dirname "$0")" && pwd)
declare -A volume=([plain]=build-$1 [limits]=build-$1-limits [quiet]=build-$1-quiet-limits)
docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name "build-$1-$2" -e TRY="$TRY" -e PROGRAM="$PROGRAM" \
  -v "${VOLUME:-${volume[$2]}}:/work" -v "$here/../../..:/study:ro" -v ~/build_test/out:/out client-update-projects \
  bash /study/projects/cases/build/node_inside.sh "$1" "$2"
