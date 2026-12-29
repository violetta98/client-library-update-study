# Copies of the installed Go projects (volume build-PROJECT) with and without the limits, compiled. Usage: bash go_prepare.sh PROJECT [EDIT]
p=$1; edit=${2:-$p}; here=~/study/projects/cases/build; out=~/build/$p; mkdir -p $out/bin
limits="--rm --memory 8g --cpus 2 --pids-limit 3000 --network none"
if ! docker volume inspect build-$p >/dev/null 2>&1; then
  docker volume create build-$p >/dev/null
  docker run $limits --name build-$p-copy -v own-$p:/from:ro -v build-$p:/work client-update-projects bash -c "cp -a /from/old /from/new /work/"
fi
docker run $limits --name build-$p-build -v build-$p:/work -v $out:/out -v ~/study/projects/cases:/cases:ro -v gomod:/root/go/pkg/mod -v gocache:/root/.cache/go-build \
  -e GOFLAGS=-mod=mod -e GOWORK=off -e GOPROXY=off -e GOSUMDB=off client-update-projects bash -c '
  p=$1; edit=$2; git config --global --add safe.directory "*"
  for side in old new; do
    rm -rf /work/$side-limits; cp -a /work/$side /work/$side-limits
    file=$(python3 -c "import re,sys;s=open(\"/cases/build/go_edit.py\").read();print(re.search(re.escape(chr(34)+sys.argv[1]+chr(34))+r\": \(\\\"(.*?)\\\"\",s)[1])" $edit)
    python3 /cases/build/go_edit.py $edit /work/$side-limits || exit 1
    gofmt -l /work/$side-limits/$file
    diff -u --label a/$file --label b/$file /work/$side/$file /work/$side-limits/$file > /out/$side.$edit.patch
  done
  cmp /out/old.$edit.patch /out/new.$edit.patch && echo "same patch for both"
  for d in old new old-limits new-limits; do cd /work/$d
    package=./cmd/hcloud
    if [ $p != hetznercloud_cli ]; then package=./own_case; mkdir -p own_case; f=/cases/build/go_$p.go; [ -f $f ] || f=/cases/own/go_$p.go; cp $f own_case/main.go; fi
    if go build -o /out/bin/$d $package; then echo built $d; else echo BUILD FAILED $d; fi
  done' _ $p $edit 2>&1
