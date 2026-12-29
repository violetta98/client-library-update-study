"""Run the main experiment: install a small batch, measure it offline, delete it.

Batches keep the disk small. The script can be stopped and started again; finished
batches are skipped.

Usage: python3 main_run.py [parallel batches, default 4] [pilot]
Needs data/versions_plan.jsonl, or data/versions_pilot.jsonl for the pilot libraries
(see harness/install.py). Pilot results go to data/pilot_batches.
"""
import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Semaphore

ROOT = Path(__file__).resolve().parent
PILOT = "pilot" in sys.argv
BATCHES = ROOT / "data" / ("pilot_batches" if PILOT else "batches")
PLAN = ROOT / "data" / ("versions_pilot.jsonl" if PILOT else "versions_plan.jsonl")
IMAGE = "client-update-study"
FAULTS = "ok,503,429_ra,reset,stall,once_reset"
SIZE = 8
BUILDS = Semaphore(1 if PILOT else 3)  # building is heavy; the measured programs need a calm machine


def docker(volume, network, command):
    done = subprocess.run(
        ["docker", "run", "--rm", "--network", network, "-v", f"{ROOT}:/study", "-v", f"{volume}:/envs",
         "-w", "/study/harness", IMAGE, "sh", "-c", command], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def run_batch(item):
    name, versions = item
    listing, result = BATCHES / f"{name}.versions.jsonl", BATCHES / f"{name}.runs.jsonl"
    finished = BATCHES / f"{name}.done"
    if finished.exists():
        return
    listing.write_text("".join(json.dumps(v) + "\n" for v in versions))
    volume = f"cus-batch-{name}"
    with BUILDS:
        _, log = docker(volume, "bridge", f"python install.py batch ../data/{BATCHES.name}/{listing.name}; rm -rf /root/.cache")
    code, measured = docker(
        volume, "none", "cp -r /study/harness /tmp/h && cd /tmp/h && python run.py "
        f"/study/data/{BATCHES.name}/{listing.name} /study/data/{BATCHES.name}/{result.name} "
        f"--main --faults {FAULTS} --parallel 14 --limit 660")
    subprocess.run(["docker", "volume", "rm", volume], capture_output=True)
    (BATCHES / f"{name}.log").write_text(log + measured)
    lines = len(result.read_text().splitlines()) if result.exists() else 0
    if lines and code == 0:
        finished.write_text(str(lines))
    print(name, len(versions), "versions,", lines, "runs", flush=True)


def main():
    BATCHES.mkdir(exist_ok=True)
    libraries = {}
    for line in open(PLAN):
        version = json.loads(line)
        libraries.setdefault(version["library"], []).append(version)
    batches = []
    for library, versions in libraries.items():
        for i in range(0, len(versions), SIZE):
            batches.append((f"{library}-{i // SIZE:02d}", versions[i:i + SIZE]))
    random.Random(20261227).shuffle(batches)
    print(len(batches), "batches", flush=True)
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        list(pool.map(run_batch, batches))


if __name__ == "__main__":
    main()
