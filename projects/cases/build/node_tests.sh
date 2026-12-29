#!/bin/bash
# The project's own tests, once before and once after the patch, with the old release: node_tests.sh PROJECT
here=$(cd "$(dirname "$0")" && pwd)
for state in before after; do
  volume=build-$1; [ $state = after ] && volume+=-limits
  docker run --rm --network none --memory 8g --cpus 2 --pids-limit 3000 --name "build-$1-tests" -v "$volume:/work" \
    -v "$here/../..:/code:ro" -v ~/build_test/jobs:/jobs:ro -v ~/build_test/out:/out client-update-projects python3 -c '
import collections, json, sys
sys.path.insert(0, "/code")
import project
name, state = sys.argv[1:]
results, code, log = project.test_node(json.load(open(f"/jobs/{name}.ready.json")), "old", [])
json.dump({"code": code, "results": results, "log": log[-20000:]}, open(f"/out/{name}/tests.{state}.json", "w"), indent=1)
print(name, state, "exit", code, dict(collections.Counter(results.values())))' "$1" $state
done
