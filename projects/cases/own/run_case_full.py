"""Like ../run_case.py, but keeps the full requests (method, path, headers, body) in the form that analysis/compare.py reads.

Usage: python3 run_case_full.py LIBRARY METHOD PATH OUT.json -- COMMAND     (the command finds the server in SERVICE_URL)
LIBRARY names the replies in harness/responses.py, or is a JSON file with own replies:
{"body": [["part of METHOD PATH", reply], ...], "headers": {...}, "write_status": 201}
"""
import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("HARNESS") or Path(__file__).resolve().parents[3] / "harness")))
import responses  # noqa: E402
from server import FAULTS, Server  # noqa: E402

LIMIT = 660
FAULTS = tuple(f for f in FAULTS if f in (os.environ.get("ONLY") or " ".join(FAULTS)).split())  # ONLY=ok for a first try
KEEP = 40  # stored per run: so many attempts and so many other requests; the numbers of both are always complete


def replies(library):
    if not library.endswith(".json"):
        return responses.body_for(library), responses.headers_for(library), responses.status_for(library)
    own = json.loads(Path(library).read_text())
    responses.BODIES["own"] = [(part, value.encode() if isinstance(value, str) else value) for part, value in own["body"]]
    return responses.body_for("own"), own.get("headers", {}), lambda method, path: own.get("write_status", 200) if method in ("POST", "PUT") else 200


async def once(library, method, path, command, fault):
    server = Server(fault, method, path, *replies(library))
    url = await server.start()
    process = await asyncio.create_subprocess_exec(*command, env={**os.environ, "SERVICE_URL": url}, start_new_session=True,
                                                   stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    begin = time.time()
    task = asyncio.ensure_future(process.communicate())
    while not task.done():
        await asyncio.sleep(0.2)
        attempts = server.attempts()
        if time.time() - (attempts[0]["time"] if attempts else begin) > LIMIT:
            os.killpg(process.pid, signal.SIGKILL)
            break
    ended = time.time() if task.done() else None
    log = (await task)[1].decode(errors="replace")
    attempts = server.attempts()
    server.stop()
    others = [r for r in server.requests if not r["operation"]]
    times = [r["time"] for r in attempts]
    return {"fault": fault, "attempts": len(attempts), "seconds": round(ended - times[0], 2) if ended and times else None,
            "code": process.returncode if ended else None, "censored": ended is None,
            "gaps": [round(b - a, 3) for a, b in zip(times, times[1:])][:KEEP],
            "error": log[-300:] or "failed" if ended and process.returncode else "", "log": log[-600:],
            "total_requests": len(server.requests), "requests": sorted(attempts[:KEEP] + others[:KEEP], key=lambda r: r["time"])}


async def main():
    library, method, path, out = sys.argv[1:5]
    jobs = [once(library, method, path, sys.argv[6:], fault) for fault in FAULTS for _ in range(5)]
    results = await asyncio.gather(*jobs)
    Path(out).write_text(json.dumps(results, indent=1))
    for fault in FAULTS:
        mine = [r for r in results if r["fault"] == fault]
        print(f"{fault:11}", "attempts", [r["attempts"] for r in mine], "seconds", [r["seconds"] for r in mine], "exit", {r["code"] for r in mine},
              ([f"{q['method']} {q['path']}" for q in mine[0]["requests"]][:12] if fault == "ok" else ""),
              mine[0]["log"][-160:].replace("\n", " ") if fault in ("ok", "503") else "")


if __name__ == "__main__":
    asyncio.run(main())
