"""Keep the communication contract of a program in a file and see what an update of a library changes in it.

  python contract.py record contract.json -- COMMAND    run the program against a local server and save what it does
  python contract.py check  contract.json -- COMMAND    run it again, print the differences, exit with 1 if there are any
  python contract.py rules  contract.json --attempts 3 --limit 20 -- COMMAND
                                                        for the build: the request is the saved one, and under every failure
                                                        your own rules hold; exit with 1 if not

COMMAND makes one call to the service. It finds the address of the local server in the variable SERVICE_URL.
Options: --method and --path (regular expressions) name the request that fails; --reply FILE is the normal answer;
--limit SECONDS ends a call that has no time limit of its own (default 90); --redis uses the Redis protocol;
--version is the installed version of the library: a request that names it is then not reported as changed.
For rules: --attempts is the largest number of requests for one call; --once forbids a second request after a lost reply.
"""
import argparse
import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "harness"), str(ROOT / "analysis")]
from compare import failure_change, request_changes  # noqa: E402
from server import FAULTS, RedisServer, Server  # noqa: E402

WORDS = {"503": "the service answers 503", "429_ra": "the service answers 429, Retry-After: 2", "reset": "every connection drops",
         "stall": "the service never answers", "once_reset": "the first connection drops after the request arrived"}


START = 120  # seconds that a program may need until its first request


async def call(command, fault, args, delay=0):
    await asyncio.sleep(delay)
    reply = Path(args.reply).read_bytes() if args.reply else b"{}"
    server = (RedisServer if args.redis else Server)(fault, args.method, args.path, reply)
    url = await server.start()
    if args.redis:
        url = url.replace("http", "redis")
    process = await asyncio.create_subprocess_exec(*command, env={**os.environ, "SERVICE_URL": url}, start_new_session=True,
                                                   stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    running = asyncio.ensure_future(process.communicate())
    until = time.time() + START
    while not running.done() and time.time() < until:
        await asyncio.wait([running], timeout=0.05)
        if server.attempts():  # the limit counts from the first request, not from the start of the program
            until = server.attempts()[0]["time"] + args.limit
    ended = time.time() if running.done() else None
    if ended is None:
        os.killpg(process.pid, signal.SIGKILL)
    _, errors = await running
    server.stop()
    attempts = server.attempts()
    if not attempts:
        raise ValueError(f"The program sent no request that fits --method and --path ({fault}). Its error:\n{errors.decode()[-1500:]}")
    return {"fault": fault, "attempts": len(attempts), "censored": ended is None,
            "block_s": None if ended is None else round(ended - attempts[0]["time"], 2),
            "error": "" if process.returncode == 0 else "failed", "version": args.version,
            "gaps": [round(b["time"] - a["time"], 2) for a, b in zip(attempts, attempts[1:])],
            "requests": server.requests if fault == "ok" else []}


async def measure(command, args):
    """Two normal calls at different times, so that changing values are known; one call for each failure."""
    slots = asyncio.Semaphore(args.parallel)

    async def one(fault, delay=0):
        async with slots:
            return await call(command, fault, args, delay)

    results = await asyncio.gather(one("ok", 2), *(one(fault) for fault in FAULTS))
    return {"ok": results[:2], **{r["fault"]: r for r in results[2:]}}


def words(run):
    wait = "no end within the limit" if run["censored"] else f"over after {run['block_s']} s"
    return f"{run['attempts']} request(s), {wait}, " + ("error" if run["error"] or run["censored"] else "success")


def broken_rules(new, args):
    """The failures under which the call breaks the rules of the project, in words."""
    for fault, text in WORDS.items():
        run = new[fault]
        if run["attempts"] > args.attempts:
            yield f"{text}: {run['attempts']} requests, the rule allows {args.attempts}"
        if run["censored"]:
            yield f"{text}: the call is not over after {args.limit:g} s"
    if args.once and new["once_reset"]["attempts"] > 1:
        yield f"{WORDS['once_reset']}: the request is sent again"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("record", "check", "rules"))
    parser.add_argument("file")
    for name, default in (("--method", ".*"), ("--path", ".*"), ("--reply", None), ("--version", "")):
        parser.add_argument(name, default=default)
    parser.add_argument("--limit", type=float, default=90)
    parser.add_argument("--parallel", type=int, default=3, help="programs that run at the same time")
    parser.add_argument("--redis", action="store_true")
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("command", nargs="+")
    args = parser.parse_args()
    try:
        new = asyncio.run(measure(args.command, args))
    except ValueError as problem:
        sys.exit(str(problem))
    if any(run["error"] or run["censored"] for run in new["ok"]):
        print("Warning: the normal call failed. Give an answer that the program accepts with --reply.")
    if args.action == "record":
        Path(args.file).write_text(json.dumps(new, indent=1) + "\n")
        for fault, text in WORDS.items():
            print(f"{text}: {words(new[fault])}")
        return
    old, changed = json.loads(Path(args.file).read_text()), 0
    for name, before, after in request_changes(old["ok"], new["ok"]):
        print(f"request, {name}: {before} -> {after}")
        changed += 1
    if args.action == "rules":
        problems = list(broken_rules(new, args))
        print("\n".join(problems) or "Your rules hold under every failure.")
        sys.exit(bool(changed or problems))
    for fault, text in WORDS.items():
        repeated = fault == "once_reset" and old[fault]["attempts"] != new[fault]["attempts"]
        if repeated or failure_change(old[fault], new[fault]):
            print(f"{text}: {words(old[fault])} -> {words(new[fault])}")
            changed += 1
    print("No difference." if not changed else f"{changed} difference(s). If they are wanted, record the contract again.")
    sys.exit(bool(changed))


if __name__ == "__main__":
    main()
