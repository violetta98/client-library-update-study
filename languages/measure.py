"""Measure built versions of Node.js, Java or Go libraries. Server, faults and output are those of ../harness.

Usage: python measure.py LANGUAGE VERSIONS.jsonl OUT.jsonl [--faults ok,503] [--main] [--parallel 14] [--limit 660]
Run this inside the container started with --network none.
"""
import argparse
import asyncio
import json
import os
import random
import signal
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
from responses import body_for, dumps, headers_for, status_for
from run import REDIS_FAULTS, SEED, chosen_for_control, wait_for_calm, wait_for_result
from server import RedisServer, Server, trust

FAULTS = "ok,503,429_ra,reset,stall,once_reset"


def answers(settings):
    """The body comes from the list in libraries.json, or from the Python client of the same service."""
    if "body" not in settings:
        return body_for(settings.get("service"))
    choices = settings["body"]

    def choose(method, path):
        for part, value in choices:
            if part in f"{method} {path} ":
                return value.encode() if isinstance(value, str) else dumps(value)
        return b"{}"
    return choose


def make_server(settings, operation, fault):
    method, path = settings[operation]
    service = settings.get("service")
    if settings.get("redis"):
        return RedisServer(fault, method, path)
    status = status_for(service)
    if "write_status" in settings:
        def status(method, path):
            return settings["write_status"] if method in ("POST", "PUT") else 200
    return Server(fault, method, path, answers(settings), settings.get("headers", headers_for(service)), status)


def command(language, library, folder, url, operation):
    if language == "node":
        return ["node", str(HERE / "node" / ("explicit.mjs" if os.environ.get("EXPLICIT") else "adapters.mjs")), library, url, operation, folder]
    if language == "java":
        return ["java", "-Xmx160m", "-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC", "-cp",
                f"{folder}/classes:{folder}/lib/*", "Main", url, operation]
    return [f"{folder}/app", url, operation]


async def run_one(language, settings, job, limit):
    library, version, operation, fault, rep = job
    server = make_server(settings, operation, fault)
    url = await server.start()
    folder = f"/envs/{library.replace('/', '_').replace(':', '_')}/{version}"
    env = {"PATH": os.environ["PATH"], "HOME": "/tmp", "LANG": "C.UTF-8", "NO_PROXY": "*",
           "AWS_EC2_METADATA_DISABLED": "true", **trust()}
    if "RETRIES" in os.environ:  # set by repeat_run.py for the runs with explicit settings
        env["RETRIES"] = os.environ["RETRIES"]
    process = await asyncio.create_subprocess_exec(
        *command(language, library, folder, url, operation), env=env, cwd="/tmp",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True)
    censored = False
    try:
        output, errors = await wait_for_result(process, server, limit)
    except asyncio.TimeoutError:
        censored, output, errors = True, b"", b""
        os.killpg(process.pid, signal.SIGKILL)
        await process.wait()
    server.stop()
    result = {"start": None, "seconds": None, "error": errors.decode(errors="replace")[-300:] or "no result"}
    for line in output.decode(errors="replace").splitlines():
        if line.startswith("@@"):
            result = json.loads(line[2:])
    attempts = server.attempts()
    times = [r["time"] for r in attempts]
    block = round(result["start"] + result["seconds"] - times[0], 2) if times and result["start"] else None
    return {
        "library": library, "version": version, "operation": operation, "fault": fault, "rep": rep,
        "attempts": len(attempts), "preflight": len(server.requests) - len(attempts),
        "block_s": block, "censored": censored,
        "gaps": [round(b - a, 2) for a, b in zip(times, times[1:])][:50],
        "error": "censored" if censored else result["error"], "call": result.get("variant", 0),
        "requests": server.requests if fault == "ok" or not attempts else [],
    }


def listed_cells(path, row):
    cells = [json.loads(line) for line in open(path)]
    return [(c["library"], c["version"], c["operation"], c["fault"]) for c in cells
            if (c["library"], c["version"]) == (row["library"], row["version"])]


def planned_runs(row, settings, faults, main):
    """Yield every run of one version: successful calls twice, 10% of the fault cells twice."""
    for operation in ("read", "write"):
        for fault in faults if settings.get(operation) else ():
            if settings.get("redis") and fault not in REDIS_FAULTS:
                continue
            cell = (row["library"], row["version"], operation, fault)
            twice = main and (fault == "ok" or chosen_for_control(*cell))
            for rep in range(2 if twice else 1):
                yield (*cell, rep)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("language")
    parser.add_argument("versions")
    parser.add_argument("out")
    parser.add_argument("--faults", default=FAULTS)
    parser.add_argument("--parallel", type=int, default=14)
    parser.add_argument("--limit", type=float, default=660)
    parser.add_argument("--main", action="store_true")
    parser.add_argument("--cells", help="JSON lines with library, version, operation, fault: run only these")
    parser.add_argument("--reps", type=int, default=5, help="repetitions of the listed cells")
    args = parser.parse_args()
    libraries = json.loads((HERE / args.language / "libraries.json").read_text())
    done = set()
    if os.path.exists(args.out):
        for line in open(args.out):
            r = json.loads(line)
            done.add((r["library"], r["version"], r["operation"], r["fault"], r["rep"]))
    jobs = []
    for row in map(json.loads, open(args.versions)):
        if row["variant"]:
            if args.cells:
                planned = [(*cell, rep) for cell in listed_cells(args.cells, row) for rep in range(args.reps)]
            else:
                planned = planned_runs(row, libraries[row["library"]], args.faults.split(","), args.main)
            jobs += [job for job in planned if job not in done]
    random.Random(SEED).shuffle(jobs)
    print(len(jobs), "runs", flush=True)
    gate = asyncio.Semaphore(args.parallel)
    with open(args.out, "a") as out:
        async def guarded(job):
            async with gate:
                await wait_for_calm()
                record = await run_one(args.language, libraries[job[0]], job, args.limit)
                out.write(json.dumps(record) + "\n")
                out.flush()
        await asyncio.gather(*(guarded(job) for job in jobs))


if __name__ == "__main__":
    asyncio.run(main())
