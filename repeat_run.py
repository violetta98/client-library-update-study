"""Build the versions of a plan again and run each listed cell five times (without a list of cells: as in the main run).

Usage: python3 repeat_run.py python|node|java|go NAME [parallel batches, default 6] [repetitions, default 5]
Input: data/NAME_versions.jsonl and data/NAME_cells.jsonl (see analysis/plan_repeats.py). Output: data/NAME/
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Semaphore

ROOT = Path(__file__).resolve().parent
LANGUAGE, NAME = sys.argv[1:3]
OUT = ROOT / "data" / NAME
SIZE = 8
BUILDS = Semaphore(3)
# Runs named explicit... use the adapters that set a time limit and a number of retries themselves.
# explicit0...: no retries at all, explicit and explicit2: two retries.
EXPLICIT = ["-e", "EXPLICIT=1", "-e", "RETRIES=" + ("0" if NAME.startswith("explicit0") else "2")] if NAME.startswith("explicit") else []
if NAME.startswith("rich"):  # error bodies with the fields that real services add
    EXPLICIT = ["-e", "RICH_ERRORS=1"]
REAL = re.match(r"real([a-z]+\d+)_", NAME)  # a real server behind a proxy, see real/run_real.py
if REAL:
    EXPLICIT = ["-e", "REAL=" + REAL[1] + {"r": ":6379", "e": ":9200", "m": ":9000"}[REAL[1][0]]]
RUNTIME = NAME.startswith("runtime")  # another version of Python, Node.js, Java or Go, see languages/Dockerfile.runtime
if RUNTIME:
    EXPLICIT = ["-e", "PYTHONS=3.14"]
if NAME.startswith("https"):  # the server speaks HTTPS, see https_check.sh
    EXPLICIT = ["-e", "HTTPS=1"]
LIMIT = 90 if NAME.startswith(("check", "https")) else 660  # the test of the simple check waits as long as tool/contract.py
REPS = int(sys.argv[4]) if len(sys.argv) > 4 else 5


def docker(volume, network, folder, image, command, shared=()):
    done = subprocess.run(["docker", "run", "--rm", "--network", network, *EXPLICIT, "-v", f"{ROOT}:/study", "-v", f"{volume}:/envs",
                           *shared, "-w", folder, image, "sh", "-c", command], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def run_batch(item):
    name, versions = item
    listing, result = f"/study/data/{NAME}/{name}.versions.jsonl", f"/study/data/{NAME}/{name}.runs.jsonl"
    finished = OUT / f"{name}.done"
    if finished.exists():
        return
    (OUT / f"{name}.versions.jsonl").write_text("".join(json.dumps(v) + "\n" for v in versions))
    volume = ("jenvs-real" if REAL else "jenvs-runtime" if RUNTIME else NAME.split("_")[0].replace("explicit", "jenvs-explicit") if "EXPLICIT=1" in EXPLICIT else "jenvs") if LANGUAGE == "java" else f"cus-{NAME}-{name}".lower()
    if (ROOT / "data" / f"{NAME}_cells.jsonl").exists():
        cells = f"--cells /study/data/{NAME}_cells.jsonl --reps {REPS} --parallel 14 --limit {LIMIT}"
    else:  # the plan of the main run, for libraries that must be measured again
        cells = f"--main --parallel 14 --limit {LIMIT}"
    if LANGUAGE == "python":
        image, folder = "client-update-study", "/study/harness"
        build, shared = f"python install.py batch {listing}", ()
        measure = f"python run.py {listing} {result} --faults ok,503,429_ra,reset,stall,once_reset {cells}"
    else:
        image, folder = "client-update-languages", "/study/languages"
        build = f"python prepare.py batch {LANGUAGE} {listing}"
        shared = {"java": ("-v", "jm2:/root/.m2"), "go": ("-v", "gomod:/root/go/pkg/mod", "-v", "gocache:/root/.cache/go-build")
                  }.get(LANGUAGE, ())
        measure = f"python measure.py {LANGUAGE} {listing} {result} {cells}"
    if RUNTIME:
        image = "client-update-runtime"
    if NAME.startswith("https"):  # some Python clients read only the list of the package certifi
        measure = "find /envs -name cacert.pem -exec sh -c 'cat /study/data/tls/ca.pem >> \"$1\"' _ {} \\; ; " + measure
    with BUILDS:
        built, log = docker(volume, "bridge", folder, image, build, shared)
    if LANGUAGE == "go":  # files in use are younger; the cache would grow to 100 GB otherwise
        docker(volume, "none", "/", image, "find /root/.cache/go-build -type f -mmin +240 -delete", shared)
    code, measured = docker(volume, "real" if REAL else "none", folder, image, measure)
    if LANGUAGE != "java":
        subprocess.run(["docker", "volume", "rm", volume], capture_output=True)
    (OUT / f"{name}.log").write_text(log + measured)
    if built == 0 and code == 0:
        finished.write_text("")
    print(name, len(versions), "versions, codes", built, code, flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    libraries = {}
    for version in map(json.loads, open(ROOT / "data" / f"{NAME}_versions.jsonl")):
        libraries.setdefault(version["library"], []).append(version)
    batches = []
    for library, versions in libraries.items():
        name = re.sub(r"[^A-Za-z0-9.-]+", "_", library).strip("_")
        batches += [(f"{name}-{i // SIZE:02d}", versions[i:i + SIZE]) for i in range(0, len(versions), SIZE)]
    print(len(batches), "batches", flush=True)
    with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 6) as pool:
        list(pool.map(run_batch, batches))


if __name__ == "__main__":
    main()
