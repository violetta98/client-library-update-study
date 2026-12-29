# The runs of protocol/BUILD_TEST.md for one Go project. Usage: bash go_measure.sh PROJECT old|new|quiet
# old: record both states, runs (a) and (b). new: runs (c) and (d), both checks. quiet: step 5. Results: ~/build/PROJECT/runs
p=$1; step=$2; out=~/build/${OUT:-$p}; mkdir -p $out/runs
docker run --rm --name build-$p-$step --network none --memory 8g --cpus 2 --pids-limit 3000 -v ~/study:/study:ro -v $out:/out client-update-projects bash -c '
p=$1; step=$2; replies=/study/projects/cases/build/go_replies; tool="python3 /study/tool/contract.py"; once=""; command=/tmp/case
case $p in
  k8sgpt-ai_k8sgpt) request="--method POST --path /chat/completions --reply $replies/openai.json"; once=--once ;;
  hetznercloud_cli) request="--method GET --path /servers --reply $replies/hcloud.json"; command="bash /study/projects/cases/own/go_hetznercloud_cli.sh" ;;
  novaura_storyden) request="--method GET --path /Accounts --reply $replies/twilio.json" ;;
  strelov1_freehire) request="--method POST --path / --reply $replies/sqs.json" ;;
  thomaspoignant_go-feature-flag) request="--method POST --path / --reply $replies/sqs.json"; once=--once ;;
  blackrock_axis) request="--method POST --path /conversations.list --reply /study/projects/cases/own/replies/go_slack.json"
                  tool="python3 /study/projects/cases/build/go_contract_replies.py" ;;
  kyverno_kyverno) request="--method GET --path /manifests/latest --reply $replies/registry.json"
                   tool="python3 /study/projects/cases/build/go_contract_tls.py" ;;
esac
one() {  # one NAME PROGRAM ACTION CONTRACT [OPTIONS]: run, keep output, exit code and seconds
  name=$1; program=$2; action=$3; file=$4; shift 4
  cp --remove-destination /out/bin/$program /tmp/case
  begin=$(date +%s.%N)
  $tool $action /out/runs/$file $request "$@" -- $command > /tmp/text 2>&1; code=$?
  { echo "$ contract.py $action $file $request $* -- $program"; cat /tmp/text; echo "exit $code"; echo "seconds $(echo "$(date +%s.%N) - $begin" | bc 2>/dev/null || python3 -c "import time;print(time.time()-$begin)")"; } > /out/runs/$name.txt
  echo "== $name exit $code"; cut -c1-300 /tmp/text
}
rules="--attempts 3 --limit 20 $once"
if [ $step = old ]; then
  one record_unpatched old record unpatched.json; one record_patched old-limits record patched.json
  for i in 1 2 3 4 5; do one a$i old rules unpatched.json $rules; one b$i old-limits rules patched.json $rules; done
elif [ $step = new ]; then
  for i in 1 2 3 4 5; do one c$i new-limits rules patched.json $rules; one d$i new rules unpatched.json $rules; done
  one check_unpatched new check unpatched.json --limit 90; one check_patched new-limits check patched.json --limit 90
else
  one record_quiet quiet-old-limits record quiet.json
  for i in 1 2 3 4 5; do one q$i quiet-new-limits rules quiet.json $rules; done
fi' _ $p $step > $out/$step.log 2>&1
