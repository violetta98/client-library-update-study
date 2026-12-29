#!/bin/bash
# copy.sh NAME : build-NAME -> build-NAME-limits, with the limits written in; patch to patches/NAME.patch
n=$1; mkdir -p patches; docker volume create build-$n-limits >/dev/null
docker run --rm --network none --memory 8g --cpus 2 -v build-$n:/a:ro -v build-$n-limits:/work -v $HOME/build_test:/bt client-update-projects bash -c "
cp -a /a/old /a/new /work/ && for s in old new; do python3 -I /bt/edit.py ${n%-quiet} /work/\$s; done
cd /work/old && git -c safe.directory=* diff -- . \":!*package.json\" \":!*lock*\" \":!*pnpm*\" > /bt/patches/$n.patch"
echo "$n copied $?"
