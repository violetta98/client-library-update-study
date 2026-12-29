# Runs (a) to (d), the two checks and step 5 of protocol/BUILD_TEST.md for one project, one after the other, without network.
# Usage (on the machine): bash projects/cases/build/python_run.sh PROJECT ROOT PROGRAM read|write yes|no     (the last word: is there a pair for step 5)
name=$1; root=$2; program=$3; quiet=$5; out=~/build/$name; mkdir -p $out
once=""; [ "$4" = write ] && once=--once
run() {  # STATE ENVIRONMENT LABEL ARGUMENTS...
  state=$1; env=$2; label=$3; shift 3
  begin=$(date +%s.%N)
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name build-$name-$label \
    -v build-$name:/work:ro -v ~/study:/study:ro -v $out:/out -w /tmp -e PYTHONPATH=/work/$state/$root/src:/work/$state/$root \
    -e PYTHONDONTWRITEBYTECODE=1 -e PATH=/work/env-$env/bin:/usr/local/bin:/usr/bin:/bin client-update-projects \
    /usr/local/bin/python3 /study/projects/cases/build/python_save.py /out/$label.json "$@" --reply /study/projects/cases/build/replies/python_$name.json \
    -- /work/env-$env/bin/python /study/projects/cases/own/$program > $out/$label.txt 2>&1
  code=$?
  echo "$label,$code,$(python3 -c "import time; print(round(time.time() - $begin, 1))")" >> $out/runs.csv
}
echo "run,exit code,seconds with the start of the container" > $out/runs.csv
run plain old record_plain record /out/contract_plain.json
run limits old record_limits record /out/contract_limits.json
rules="--attempts 3 --limit 20 $once"
for i in 1 2 3 4 5; do
  run plain old a$i rules /out/contract_plain.json $rules
  run limits old b$i rules /out/contract_limits.json $rules
  run limits new c$i rules /out/contract_limits.json $rules
  run plain new d$i rules /out/contract_plain.json $rules
done
run plain new check_plain check /out/contract_plain.json --limit 90
run limits new check_limits check /out/contract_limits.json --limit 90
if [ "$quiet" = yes ]; then
  run limits q1 record_quiet record /out/contract_quiet.json
  for i in 1 2 3 4 5; do run limits q2 q$i rules /out/contract_quiet.json $rules; done
fi
# The project's own tests with the old release, before and after the patch
for state in plain limits; do
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name build-$name-tests-$state -v build-$name:/work -v $out:/out \
    -w /work/$state/$root -e CI=true -e PYTHONPATH=/work/$state/$root/src:/work/$state/$root -e PATH=/work/env-old/bin:/usr/local/bin:/usr/bin:/bin client-update-projects \
    timeout 1500 /work/env-old/bin/python -m pytest -q -x --maxfail=1000 -p no:cacheprovider --continue-on-collection-errors \
    --junitxml=/out/tests_$state.xml -o addopts= > $out/tests_$state.txt 2>&1
  echo "tests_$state,$?," >> $out/runs.csv
done
echo "$name finished $(date +%T)" >> ~/build/log/runs.log
