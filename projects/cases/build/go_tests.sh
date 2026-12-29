# Tests of a project before and after the patch, with the old release. Usage: bash go_tests.sh PROJECT
p=$1
for side in old old-limits; do
  docker run --rm --name build-$p-tests --network none --memory 8g --cpus 2 --pids-limit 3000 -v build-$p:/work -v ~/study/projects:/code:ro -v ~/own/$p/ready.json:/job.json:ro \
    -v ~/build/$p:/out -v gomod:/root/go/pkg/mod -v gocache:/root/.cache/go-build client-update-projects python3 /code/cases/build/go_tests.py /job.json $side /out/tests_$side.json
done > ~/build/$p/tests.log 2>&1
