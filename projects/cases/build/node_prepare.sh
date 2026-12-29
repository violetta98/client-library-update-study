#!/bin/bash
# prepare one project: volume build-NAME (old and new side, unchanged)
n=$1
docker volume create build-$n >/dev/null
docker run --rm --network bridge --memory 8g --cpus 2 --pids-limit 3000 --name build-$n-prepare -v build-$n:/work -v $HOME/study/projects:/code:ro -v $HOME/build_test/jobs:/out -w /work client-update-projects python3 /code/project.py prepare /out/$n.job.json /out/$n.ready.json
echo "$n $? $(date +%T)"
