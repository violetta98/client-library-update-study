# The runs of python_run.sh again with the corrected contract.py (folder tool2 on the machine), without the project's own tests. Results in ~/build2.
# Usage (on the machine): bash projects/cases/build/python_run2.sh PROJECT ROOT PROGRAM read|write yes|no     (the last word: is there a pair for step 5)
# With SUFFIX=-201 ANSWER_STATUS=201 before it: the runs of OpenSandbox with the status that a real server sends.
name=$1; root=$2; program=$3; quiet=$5; out=~/build2/$name$SUFFIX; mkdir -p $out
once=""; [ "$4" = write ] && once=--once
run() {  # STATE ENVIRONMENT LABEL ARGUMENTS...
  state=$1; env=$2; label=$3; shift 3
  begin=$(date +%s.%N)
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name build2-$name$SUFFIX-$label \
    -v build-$name:/work:ro -v ~/study:/study:ro -v $out:/out -w /tmp -e PYTHONPATH=/work/$state/$root/src:/work/$state/$root \
    -e TOOL=tool2 -e ANSWER_STATUS=$ANSWER_STATUS -e PYTHONDONTWRITEBYTECODE=1 -e PATH=/work/env-$env/bin:/usr/local/bin:/usr/bin:/bin client-update-projects \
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
echo "$name$SUFFIX finished $(date +%T)" >> ~/build2/runs.log
