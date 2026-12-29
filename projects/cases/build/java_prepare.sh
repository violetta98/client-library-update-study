#!/bin/bash
# java_prepare.sh PROJECT: tests of the project (old release), then the limits in both copies (volume build-PROJECT), compile, tests again.
p=$1; here=~/study/projects/cases/build; out=~/build/out; jobs=~/own/out
docker run --rm --name build-$p-prepare --network none --memory 8g --cpus 2 --pids-limit 3000 -v build-$p:/work -v pairs-m2:/root/.m2 -v ~/study/languages/java/settings.xml:/settings.xml:ro \
  -v ~/study/projects:/code:ro -v $out:/out -v $jobs/$p:/job:ro client-update-projects bash -c '
  p=$1; tests() { python3 -B - $1 <<P
import json, sys
sys.path.insert(0, "/code")
import project
results, code, log = project.test_java(json.load(open("/job/ready.json")), "old", [])
json.dump({"code": code, "results": results, "log": log[-8000:]}, open(f"/out/$p.tests_{sys.argv[1]}.json", "w"), indent=1)
print("tests", sys.argv[1], "exit", code, {s: list(results.values()).count(s) for s in ("passed", "failed", "skipped")})
P
  }
  tests before
  java=/opt/java17; release="--release 8"; [ $p = data-prepper ] && java=/opt/java11 && release="--release 11"
  for side in old new; do
    cp -a /work/$side /tmp/$side.before 2>/dev/null
    file=$(python3 -B /code/cases/build/java_edit.py $p /work/$side) || exit 1
    diff -u --label a/$file --label b/$file /tmp/$side.before/$file /work/$side/$file > /out/$p.$side.patch
    rm -rf /tmp/$side.before
    classes=/work/$side/${file%%/src/main/*}/target/classes; [ ${file#src/main} != $file ] && classes=/work/$side/target/classes
    [ $p = data-prepper ] && classes=/work/$side/${file%%/src/main/*}/build/classes/java/main
    ls -d $classes && $java/bin/javac -nowarn -proc:none $release -d $classes -cp "$classes:$(cat /work/cp-$side)" /work/$side/$file && echo compiled $side
  done
  cmp /out/$p.old.patch /out/$p.new.patch && echo "same patch for both"
  tests after' _ $p > $out/$p.prepare.log 2>&1
echo "exit $?" >> $out/$p.prepare.log
