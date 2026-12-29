#!/bin/sh
# java_go.sh PROJECT STATE VOLUME OLD NEW [--once]: java_runs.sh in a container without network
p=$1; state=$2; volume=$3; shift 3
docker run --rm --name build-$p-$state --network none --memory 8g --cpus 2 --pids-limit 3000 -v $volume:/work:ro -v pairs-m2:/root/.m2:ro -v build-m2:/m2:ro \
  -v ~/study/harness:/r/harness:ro -v ~/study/analysis:/r/analysis:ro -v ~/study/tool:/r/tool:ro -v ~/study/projects:/r/projects:ro -v ~/build/out:/out \
  -e HOME=/tmp -w /tmp client-update-projects sh /r/projects/cases/build/java_runs.sh $p $state "$@" > ~/build/out/$p.$state.log 2>&1
echo "exit $?" >> ~/build/out/$p.$state.log
