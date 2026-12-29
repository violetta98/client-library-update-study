#!/bin/bash
# Compile the projects on both sides, without network. Usage: build.sh VOLUME-NAME ...     (volume build-NAME)
bundle='PATH=$PWD/node_modules/.bin:$PWD/../../node_modules/.bin:$PATH; esbuild "$0" --bundle --packages=external --platform=node --format=esm --outdir=own-build'
for n in "$@"; do
  case $n in
    azure-database*) step='npm run build:lib' folder=.;;
    agenthub*) step='npm run build' folder=src_ts;;
    skrun*) step='for p in schema runtime; do (cd ../$p && ../api/node_modules/.bin/tsc); done; npm run build' folder=packages/api;;
    nexus-agents*) step=${bundle/\$0/src/adapters/gemini-adapter.ts} folder=packages/nexus-agents;;
    docs-mcp-server*) step=${bundle/\$0/src/store/DocumentManagementClient.ts} folder=.;;
    apify-mcp-server*) step='node_modules/.bin/tsc -b src' folder=.;;
  esac
  for side in old new; do
    docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 -v "build-$n:/work" -w "/work/$side/$folder" client-update-projects bash -c "$step" >out/$n.$side.build.txt 2>&1
    echo "$n $side exit $?: $(tail -2 out/$n.$side.build.txt | tr '\n' ' ' | cut -c1-200)"
  done
done
