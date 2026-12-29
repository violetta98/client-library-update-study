#!/bin/sh
# java_runs.sh PROJECT STATE OLD NEW [--once]: inside the container, all runs of one state of a project; results in /out
# Record with OLD, five times the rules with OLD, five times with NEW, one check. Class paths: /work/cp-OLD and /work/cp-NEW.
p=$1; state=$2; old=$3; new=$4; once=$5; here=$(dirname "$0")
run() {  # NAME SIDE ACTION [options]
  name=$1; side=$2; action=$3; shift 3
  begin=$(date +%s%3N)
  python3 -B "$here/java_contract.py" "$p" "$side" "/out/$p.$name.json" "$action" "/out/$p.$state.contract.json" "$@" > "/out/$p.$name.txt" 2>&1
  code=$?
  echo "exit $code seconds $(python3 -c "print(($(date +%s%3N) - $begin) / 1000)")" >> "/out/$p.$name.txt"
}
run "$state.record" "$old" record
for i in 1 2 3 4 5; do
  run "$state.$old.$i" "$old" rules --attempts 3 --limit 20 $once
  run "$state.$new.$i" "$new" rules --attempts 3 --limit 20 $once
done
run "$state.check" "$new" check --limit 90
echo done > "/out/$p.$state.done"
