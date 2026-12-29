#!/bin/bash
# Run the program of one project with the old and the new side, in containers without network.
# Usage: bash node_run.sh PROJECT ROOT LIBRARY_OR_REPLIES METHOD PATH     (ONLY=ok bash node_run.sh ... for a first try)
# The volume own-PROJECT (or own-$VOLUME) holds what projects/project.py prepared (own-monorepo-api: the same with @opentelemetry/api 1.10.0).
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p ~/own/out
for side in old new; do
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name "own-$1-$side" \
    -v "own-${VOLUME:-$1}:/work" -v "$here:/study/projects/cases/own:ro" -v "$here/../../../harness:/study/harness:ro" -v ~/own/out:/out \
    -e ONLY="$ONLY" -e PROJECT="$1" -w "/work/$side/$2" client-update-projects bash -c '
      own=/study/projects/cases/own options=
      if [ "$PROJECT" = apify-mcp-server ]; then
        openssl req -x509 -newkey rsa:2048 -nodes -days 2 -keyout /tmp/own.key -out /tmp/own.crt -subj /CN=own \
          -addext "subjectAltName=DNS:*.algolia.net,DNS:*.algolianet.com" 2>/dev/null
        export NODE_EXTRA_CA_CERTS=/tmp/own.crt OWN_HOSTS="\.algolia(net)?\.(net|com)$"
        options="--require $own/node_hosts.cjs"
      fi
      python3 $own/run_case_full.py "$2" "$3" "$4" "/out/$PROJECT.$1${ONLY:+.try}.json" -- node $options "$own/node_${PROJECT%-api}.mjs"
    ' - "$side" "$3" "$4" "$5"
done
