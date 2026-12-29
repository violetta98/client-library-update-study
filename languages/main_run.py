"""Run the main experiment for Node.js, Java or Go: build a small batch, measure it offline, delete it.

Finished batches are skipped, so the script can be stopped and started again.
Usage: python3 main_run.py node|java|go [parallel batches, default 8]
Input: data/versions_LANGUAGE.jsonl. Output: data/batches_LANGUAGE/
"""
import json
import random
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Semaphore

HERE = Path(__file__).resolve().parent
LANGUAGE = sys.argv[1]
BATCHES = HERE / "data" / f"batches_{LANGUAGE}"
IMAGE = "client-update-languages"
SIZE = 8
# Java builds stay in one volume. Java and Go share a download cache, and few of them are built at a time,
# to spare the registries and the processor.
SHARED = {"java": ["-v", "jm2:/root/.m2"],
          "go": ["-v", "gomod:/root/go/pkg/mod", "-v", "gocache:/root/.cache/go-build"]}.get(LANGUAGE, [])
BUILDS = Semaphore({"java": 4, "go": 3}.get(LANGUAGE, 100))


def built():
    """(library, version) pairs that are already in the shared volume."""
    paths = subprocess.run(["docker", "run", "--rm", "-v", "jenvs:/envs", IMAGE, "sh", "-c", "ls -d /envs/*/*/.variant"],
                           capture_output=True, text=True).stdout.split()
    return {tuple(path.split("/")[2:4]) for path in paths}


def docker(volume, network, *command):
    done = subprocess.run(["docker", "run", "--rm", "--network", network, "-v", f"{HERE.parent}:/study",
                           "-v", f"{volume}:/envs" + (":ro" if network == "none" and LANGUAGE == "java" else ""),
                           *(SHARED if network == "bridge" else []), "-w", "/study/languages", IMAGE, "python", *command],
                          capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def run_batch(item):
    name, versions = item
    folder = f"data/{BATCHES.name}"
    listing, result = f"{folder}/{name}.versions.jsonl", f"{folder}/{name}.runs.jsonl"
    finished = BATCHES / f"{name}.done"
    if finished.exists():
        return
    (HERE / listing).write_text("".join(json.dumps(v) + "\n" for v in versions))
    volume = "jenvs" if LANGUAGE == "java" else f"cus-{LANGUAGE}-{name}"
    with BUILDS:
        built, log = docker(volume, "bridge", "prepare.py", "batch", LANGUAGE, listing)
    if LANGUAGE == "go":  # the cache of the compiler grows to 100 GB otherwise
        subprocess.run(["docker", "run", "--rm", *SHARED, IMAGE, "find", "/root/.cache/go-build", "-type", "f", "-mmin", "+30", "-delete"])
    if built:  # for example a rate limit; the batch stays open and is run again later
        print(name, "not built:", log[-200:], flush=True)
        return
    code, measured = docker(volume, "none", "measure.py", LANGUAGE, listing, result, "--main")
    if LANGUAGE != "java":
        subprocess.run(["docker", "volume", "rm", volume], capture_output=True)
    (BATCHES / f"{name}.log").write_text(log + measured)
    if built == 0 and code == 0:
        finished.write_text("")
    print(name, len(versions), "versions, codes", built, code, flush=True)


def main():
    BATCHES.mkdir(exist_ok=True)
    libraries = {}
    for version in map(json.loads, open(HERE / "data" / f"versions_{LANGUAGE}.jsonl")):
        libraries.setdefault(version["library"], []).append(version)
    batches = []
    for library, versions in libraries.items():
        name = re.sub(r"[^A-Za-z0-9.-]+", "_", library).strip("_")
        for i in range(0, len(versions), SIZE):
            batches.append((f"{name}-{i // SIZE:02d}", versions[i:i + SIZE]))
    random.Random(20261227).shuffle(batches)
    if "built" in sys.argv:  # only batches whose versions are all built already
        ready = built()
        batches = [b for b in batches if all((v["library"].replace(":", "_"), v["version"]) in ready for v in b[1])]
    print(len(batches), "batches", flush=True)
    with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as pool:
        list(pool.map(run_batch, batches))


if __name__ == "__main__":
    main()
