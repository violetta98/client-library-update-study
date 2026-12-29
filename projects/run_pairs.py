"""Run project-update pairs, each in its own containers, until every update has enough usable projects.

The jobs of one update are tried in the given (random) order. A pair counts if at least 10 tests of the
project pass with the old version. Usage: python3 run_pairs.py JOBS.jsonl FOLDER [parallel updates, default 3]
"""
import json
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE = "client-update-projects"
PER_UPDATE, PER_LIBRARY, MIN_TESTS, TRIES_PER_PROJECT = 5, 8, 10, 25
SETTINGS = HERE.parent / "languages/java/settings.xml"
CACHES = {"java": ["-v", "pairs-m2:/root/.m2", "-v", f"{SETTINGS}:/settings.xml:ro"], "go": ["-v", "gomod:/root/go/pkg/mod", "-v", "gocache:/root/.cache/go-build"]}


def step(job, name, volume, folder, which, source, target, network):
    caches = CACHES.get(job["language"], [])
    done = subprocess.run(
        ["docker", "run", "--rm", "--network", network, "--memory", "8g", "--cpus", "2", "--pids-limit", "3000", "--name", f"pair-{name}-{which}"[:120],
         "-v", f"{volume}:/work", "-v", f"{HERE}:/code:ro", "-v", f"{folder}:/out", *caches, "-w", "/work", IMAGE,
         "python3", "/code/project.py", which, f"/out/{source}", f"/out/{target}"], capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr)[-600:]


def run_pair(job, folder):
    name = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{job['language']}_{job['library']}_{job['new']}_{job['repository']}")
    final = folder / f"{name}.runs.json"
    if final.exists() or (folder / f"{name}.ready.json").exists():
        return counts(final)
    (folder / f"{name}.job.json").write_text(json.dumps(job))
    volume = "pair-" + name[:150]
    code, log = step(job, name, volume, folder, "prepare", f"{name}.job.json", f"{name}.ready.json", "bridge")
    ready = json.loads((folder / f"{name}.ready.json").read_text()) if code == 0 else {"usable": False, "reason": log}
    if ready["usable"]:
        code, log = step(job, name, volume, folder, "test", f"{name}.ready.json", f"{name}.runs.json", "none")
        print(name, "tested, code", code, log[-200:], flush=True)
    else:
        print(name, "not usable:", ready["reason"][:160].replace("\n", " "), flush=True)
    subprocess.run(["docker", "volume", "rm", volume], capture_output=True)
    return counts(final)


def counts(final):
    if not final.exists():
        return False
    runs = json.loads(final.read_text())["runs"]
    return bool(runs) and sum(state == "passed" for state in runs[0]["results"].values()) >= MIN_TESTS


def run_library(jobs, folder, goal):
    """Try the projects of one library in their order until `goal` of them are usable."""
    total, used = 0, {}
    for tried, job in enumerate(jobs):
        if total >= goal or tried >= TRIES_PER_PROJECT * goal:
            break
        if used.get(job["new"], 0) < PER_UPDATE and run_pair(job, folder):
            used[job["new"]] = used.get(job["new"], 0) + 1
            total += 1
    print("==", jobs[0]["library"], "goal", goal, used, flush=True)


def main():
    jobs = [json.loads(line) for line in open(sys.argv[1])]
    libraries = {}
    for job in jobs:
        libraries.setdefault(job["library"], []).append(job)
    groups = [libraries[name] for name in sorted(libraries)]
    random.Random(20261228).shuffle(groups)
    folder = Path(sys.argv[2]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    # Every library gets its first usable project before any library gets its second one.
    for goal in range(1, PER_LIBRARY + 1):
        with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 3) as pool:
            list(pool.map(lambda group: run_library(group, folder, goal), groups))


if __name__ == "__main__":
    main()
