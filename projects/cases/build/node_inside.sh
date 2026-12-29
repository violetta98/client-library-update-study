#!/bin/bash
# All runs of one state of one project, inside the container. Usage: node_inside.sh PROJECT STATE     STATE: plain, limits, quiet, or an extra run
# PROGRAM: another program than the one in ../own
program=${PROGRAM:-/study/projects/cases/own/node_$1.mjs}
own=/study/projects/cases/own build=/study/projects/cases/build tool=/study/tool/contract.py options= once= folder=.
case $1 in
  azure-database) request=(--method 'GET|POST' --path '^/dbs');;
  agenthub) request=(--method POST --path interactions) folder=src_ts once=--once tool=$build/node_contract.py;;
  skrun) request=(--method POST --path '^/') folder=packages/api once=--once;;
  nexus-agents) request=(--method POST --path ':generateContent') folder=packages/nexus-agents once=--once;;
  docs-mcp-server) request=(--method GET --path '^/api/search');;
  apify-mcp-server) request=(--method POST --path /queries)
    openssl req -x509 -newkey rsa:2048 -nodes -days 2 -keyout /tmp/own.key -out /tmp/own.crt -subj /CN=own \
      -addext "subjectAltName=DNS:*.algolia.net,DNS:*.algolianet.com" 2>/dev/null
    export NODE_EXTRA_CA_CERTS=/tmp/own.crt OWN_HOSTS="\.algolia(net)?\.(net|com)$"
    options="--require $own/node_hosts.cjs";;
esac
request+=(--reply "$(ls $build/node_$1.reply.*)")
mkdir -p "/out/$1"
test() {  # test NAME SIDE ACTION CONTRACT [OPTIONS]: writes /out/PROJECT/NAME.txt with the output, the exit code and the seconds
  local out="/out/$1.txt" side=$2 action=$3 file="/out/$PROJECT/$4.json" start=$(date +%s.%N)
  shift 4
  (cd "/work/$side/$folder" && python3 $tool "$action" "$file" "${request[@]}" "$@" -- node $options "$program") >"$out" 2>&1
  local code=$?
  echo "exit $code, seconds $(echo "$(date +%s.%N) $start" | awk '{printf "%.1f", $1 - $2}')" >>"$out"
  echo "$out: $(tail -1 "$out")"
}
PROJECT=$1
if [ -n "$TRY" ]; then for side in $TRY; do test "$1/try.$2.$side" $side record "try.$2.$side" --limit 12; cat "/out/$1/try.$2.$side.txt"; done; exit; fi
test "$1/$2.record" old record "$2.old"
for i in 1 2 3 4 5; do
  [[ $2 = *quiet ]] || test "$1/$2.rules.old.$i" old rules "$2.old" --attempts 3 --limit 20 $once
  test "$1/$2.rules.new.$i" new rules "$2.old" --attempts 3 --limit 20 $once
done
test "$1/$2.check" new check "$2.old" --limit 90
test "$1/$2.record.new" new record "$2.new"  # not needed for the test, kept as evidence
