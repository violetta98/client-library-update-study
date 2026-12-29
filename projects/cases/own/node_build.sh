#!/bin/bash
# Two projects have no compiled files after the install; compile the one file that the program needs, packages stay outside.
# skrun needs the compiled files of two packages beside it.
build() {
  for side in old new; do
    docker run --rm --network none --memory 8g --cpus 2 -v "own-$1:/work" -w "/work/$side/$2" client-update-projects \
      bash -c 'PATH=$PWD/node_modules/.bin:$PATH:$PWD/../../node_modules/.bin; esbuild "$0" --bundle --packages=external --platform=node --format=esm --outdir=own-build' "$3"
  done
}
build nexus-agents packages/nexus-agents src/adapters/gemini-adapter.ts
build docs-mcp-server . src/store/DocumentManagementClient.ts
for side in old new; do
  for package in schema runtime; do
    docker run --rm --network none --memory 8g --cpus 2 -v own-skrun:/work -w "/work/$side/packages/$package" client-update-projects ../api/node_modules/.bin/tsc
  done
done
