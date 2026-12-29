"""Run library versions against the local server and save what it received.

Usage: python run.py VERSIONS.jsonl OUT.jsonl --faults ok,503 [--reps 1]
                     [--parallel 40] [--limit 660] [--library NAME]
Run this inside the container started with --network none.
"""
import argparse
import asyncio
import json
import os
import random
import signal
import time

from adapters import OPERATIONS
from pilot_adapters import PILOT_OPERATIONS, REDIS_FAULTS
from responses import body_for, headers_for, status_for
from server import RedisServer, Server, trust

ALL_OPERATIONS = {**OPERATIONS, **PILOT_OPERATIONS}
SEED = 20261227
IMPORT_LIMIT = 120  # seconds until the first measured request; imports can be slow


def chosen_for_control(*cell):
    """A fixed random 10% of the cells run twice, to measure false changes (A/A control)."""
    return random.Random(f"{SEED} {cell}").random() < 0.1


async def wait_for_result(process, server, limit):
    """Wait for the call. The limit counts from the first measured request."""
    task = asyncio.ensure_future(process.communicate())
    started = time.time()
    while True:
        finished, _ = await asyncio.wait([task], timeout=0.5)
        if finished:
            return task.result()
        attempts = server.attempts()
        over = time.time() - attempts[0]["time"] > limit if attempts else time.time() - started > IMPORT_LIMIT
        if over:
            raise asyncio.TimeoutError


async def wait_for_calm(most=10, longest=300):
    """Start a program only when the processor has room. Programs that wait for an answer cost nothing."""
    started = time.time()
    while time.time() - started < longest:
        await asyncio.sleep(random.uniform(0.1, 1.5))
        with open("/proc/stat") as f:
            running = next(int(line.split()[1]) for line in f if line.startswith("procs_running"))
        if running <= most:
            return


async def run_one(job, limit):
    library, version, python, operation, fault, rep = job
    methods = ALL_OPERATIONS[library]
    method, path = methods[:2] if operation == "read" else methods[2:]
    server = (RedisServer if library == "redis" else Server)(
        fault, method, path, body_for(library), headers_for(library), status_for(library))
    url = await server.start()
    env = {
        "PATH": os.environ["PATH"], "HOME": "/tmp", "LANG": "C.UTF-8", "NO_PROXY": "*",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": f"/envs/{library}/{version}",
        "AWS_EC2_METADATA_DISABLED": "true", **trust(),
    }
    if "RETRIES" in os.environ:  # set by repeat_run.py for the runs with explicit settings
        env["RETRIES"] = os.environ["RETRIES"]
    process = await asyncio.create_subprocess_exec(
        f"/usr/local/bin/python{python}", "explicit.py" if os.environ.get("EXPLICIT") else "adapters.py", library, url, operation,
        env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        start_new_session=True)
    censored = False
    try:
        output, errors = await wait_for_result(process, server, limit)
    except asyncio.TimeoutError:
        censored, output, errors = True, b"", b""
        os.killpg(process.pid, signal.SIGKILL)  # also stops child processes
        await process.wait()
    server.stop()
    result = {"start": None, "seconds": None, "error": errors.decode(errors="replace")[-300:]}
    for line in output.decode(errors="replace").splitlines():
        if line.startswith("@@"):
            result = json.loads(line[2:])
    attempts = server.attempts()
    times = [r["time"] for r in attempts]
    block = None
    if times and result["start"]:
        block = round(result["start"] + result["seconds"] - times[0], 2)
    return {
        "library": library, "version": version, "operation": operation, "fault": fault, "rep": rep,
        "attempts": len(attempts), "preflight": len(server.requests) - len(attempts),
        "block_s": block, "censored": censored,
        "gaps": [round(b - a, 2) for a, b in zip(times, times[1:])][:50],
        "error": "censored" if censored else result["error"],
        "requests": server.requests if fault == "ok" else [],
    }


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("versions")
    parser.add_argument("out")
    parser.add_argument("--faults", default="ok")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--parallel", type=int, default=40)
    parser.add_argument("--limit", type=float, default=660)
    parser.add_argument("--library")
    parser.add_argument("--main", action="store_true", help="main run: ok twice, 10%% of fault cells twice")
    parser.add_argument("--cells", help="JSON lines with library, version, operation, fault: run only these")
    args = parser.parse_args()
    wanted = None
    if args.cells:
        cells = [json.loads(line) for line in open(args.cells)]
        wanted = {(c["library"], c["version"], c["operation"], c["fault"]) for c in cells}

    done = set()
    if os.path.exists(args.out):
        for line in open(args.out):
            r = json.loads(line)
            done.add((r["library"], r["version"], r["operation"], r["fault"], r["rep"]))
    jobs = []
    for line in open(args.versions):
        v = json.loads(line)
        if not v["python"] or args.library not in (None, v["library"]):
            continue
        for operation, method in zip(("read", "write"), ALL_OPERATIONS[v["library"]][::2]):
            for fault in args.faults.split(","):
                if v["library"] == "redis" and fault not in REDIS_FAULTS:
                    continue
                if wanted is not None and (v["library"], v["version"], operation, fault) not in wanted:
                    continue
                reps = args.reps
                if args.main and (fault == "ok" or chosen_for_control(v["library"], v["version"], operation, fault)):
                    reps = 2
                for rep in range(reps):
                    key = (v["library"], v["version"], operation, fault, rep)
                    if method and key not in done:
                        jobs.append((v["library"], v["version"], v["python"], operation, fault, rep))
    random.Random(SEED).shuffle(jobs)
    print(len(jobs), "runs", flush=True)
    gate = asyncio.Semaphore(args.parallel)
    with open(args.out, "a") as out:
        async def guarded(job):
            async with gate:
                await wait_for_calm()
                record = await run_one(job, args.limit)
                out.write(json.dumps(record) + "\n")
                out.flush()
        await asyncio.gather(*(guarded(job) for job in jobs))


if __name__ == "__main__":
    asyncio.run(main())
