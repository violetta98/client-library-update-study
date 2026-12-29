# Run the own-code programs of the Go projects on the test machine. Usage: bash go_run.sh build|try|run PROJECT...
# Needs the volume own-PROJECT made by "project.py prepare" (folders old and new) and this folder in ~/study/projects/cases/own.
step=$1; shift; own=~/study/projects/cases/own
for p in "$@"; do
  case $p in
    hetznercloud_cli) arguments="/own/replies/go_hcloud.json GET /servers" ;;
    mosaxiv_clawlet) arguments="/own/replies/go_telegram.json POST /sendMessage" ;;
    thomaspoignant_go-feature-flag|strelov1_freehire) arguments="/own/replies/go_sqs.json POST /" ;;
    k8sgpt-ai_k8sgpt) arguments="openai POST /chat/completions" ;;
    blackrock_axis) arguments="/own/replies/go_slack.json POST /conversations.list" ;;
    novaura_storyden) arguments="/own/replies/go_twilio.json GET /Accounts" ;;
    kyverno_kyverno) arguments="/own/replies/go_registry.json GET /manifests/latest" ;;
  esac
  for side in old new; do (
    limits="--memory 8g --cpus 2 --pids-limit 3000 --rm --network none"
    if [ $step = build ]; then
      mkdir -p ~/own/$p/bin
      docker run $limits --name own-$p-build -v own-$p:/work -v ~/own/$p/bin:/bin_out -v $own:/own:ro -v gomod:/root/go/pkg/mod -v gocache:/root/.cache/go-build -w /work/$side \
        -e GOFLAGS=-mod=mod -e GOWORK=off -e GOPROXY=off -e GOSUMDB=off client-update-projects bash -c "
        package=./cmd/hcloud; if [ $p != hetznercloud_cli ]; then package=./own_case; mkdir -p own_case; cp /own/go_$p.go own_case/main.go; fi
        go build -o /bin_out/$side \$package" 2>&1 | tail -15
      ls -l ~/own/$p/bin/$side
    else
      command=/tmp/case; [ $p = hetznercloud_cli ] && command="bash /own/go_hetznercloud_cli.sh"
      docker run $limits --name own-$p-$side -v ~/own/$p:/out -v $own:/own:ro -v ~/study/harness:/harness:ro -e HARNESS=/harness client-update-projects \
        bash -c "cp /out/bin/$side /tmp/case; ONLY=$([ $step = try ] && echo ok) python3 /own/run_case_full.py $arguments /out/$side.json -- $command" > ~/own/$p/$side.log 2>&1
      echo "== $p $side"; cat ~/own/$p/$side.log
    fi ) &
    [ $step = run ] || wait  # the measurement is mostly waiting, so both sides run at once
  done
  wait
done
