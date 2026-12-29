# Run the program of one project on both sides, five times per fault, at most AT_ONCE (default 10) programs together, without network.
# Usage (on the machine, in ~/study): bash projects/cases/own/python_run.sh VOLUME ROOT PROGRAM LIBRARY_OR_REPLIES METHOD PATH OUT
volume=$1; root=$2; program=$3; replies=$4; method=$5; path=$6; out=$7
mkdir -p ~/own/results
for side in old new; do
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name own-run-$out-$side \
    -v own-$volume:/work -v ~/study:/study:ro -v ~/own/results:/out -w /tmp -e PYTHONPATH=/work/$side/$root/src:/work/$side/$root \
    -e PYTHONDONTWRITEBYTECODE=1 -e AT_ONCE=${AT_ONCE:-10} -e PATH=/work/env-$side/bin:/usr/local/bin:/usr/bin:/bin client-update-projects \
    /usr/local/bin/python3 /study/projects/cases/own/python_limited.py "$replies" "$method" "$path" /out/$out.$side.json -- \
    /work/env-$side/bin/python /study/projects/cases/own/$program || echo "$side failed"
done
