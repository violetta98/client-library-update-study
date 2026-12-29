# Step 5: the project with limits and an earlier pair of releases that RQ1 measured as unchanged. Usage: bash go_quiet.sh PROJECT MODULE OLDER NEWER
p=$1; out=~/build/$p; edit=$p; job="$2 $3 $4"
docker run --rm --name build-$p-quiet --network bridge --memory 8g --cpus 2 --pids-limit 3000 -v build-$p:/work -v $out:/out -v ~/study/projects/cases:/cases:ro -v gomod:/root/go/pkg/mod -v gocache:/root/.cache/go-build \
  -e GOFLAGS=-mod=mod -e GOWORK=off client-update-projects bash -c '
  module=$1; p=$4; git config --global --add safe.directory "*"
  for side in old:$2 new:$3; do d=quiet-${side%%:*}-limits; v=${side#*:}
    rm -rf /work/$d; cp -a /work/old-limits /work/$d; cd /work/$d
    go get $module@$v 2>&1 | tail -20
    echo "installed $(go list -m $module)"
    package=./cmd/hcloud; [ $p != hetznercloud_cli ] && package=./own_case
    if go build -o /out/bin/$d $package; then echo built $d; else echo BUILD FAILED $d; fi
    diff /work/old-limits/go.mod go.mod
  done' _ $job $p > $out/quiet_install_$3.log 2>&1
