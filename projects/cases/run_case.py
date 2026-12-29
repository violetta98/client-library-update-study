"""Run one call of a project's own code against the test server, five times per fault.

Usage: python3 run_case.py LIBRARY METHOD PATH OUT.json -- COMMAND     (the command finds the server in SERVICE_URL)
LIBRARY names the replies in harness/responses.py; METHOD and PATH are regular expressions for the measured request.
"""
import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("HARNESS", Path(__file__).resolve().parents[2] / "harness"))))
from responses import body_for, headers_for, status_for  # noqa: E402
from server import FAULTS, Server  # noqa: E402

LIMIT = 660


async def once(library, method, path, command, fault):
    server = Server(fault, method, path, body_for(library), headers_for(library), status_for(library))
    url = await server.start()
    process = await asyncio.create_subprocess_exec(*command, env={**os.environ, "SERVICE_URL": url}, start_new_session=True,
                                                   stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    task = asyncio.ensure_future(process.communicate())
    while not task.done():
        await asyncio.sleep(0.2)
        attempts = server.attempts()
        if attempts and time.time() - attempts[0]["time"] > LIMIT:
            os.killpg(process.pid, signal.SIGKILL)
            break
    ended = time.time() if task.done() else None
    errors = (await task)[1].decode(errors="replace")
    attempts = server.attempts()
    server.stop()
    return {"fault": fault, "attempts": len(attempts), "seconds": round(ended - attempts[0]["time"], 2) if ended and attempts else None,
            "code": process.returncode if ended else None, "requests": [f"{r['method']} {r['path']}" for r in server.requests][:12], "error": errors[-300:]}


async def main():
    library, method, path, out = sys.argv[1:5]
    jobs = [once(library, method, path, sys.argv[6:], fault) for fault in FAULTS for _ in range(5)]
    results = await asyncio.gather(*jobs)
    Path(out).write_text(json.dumps(results, indent=1))
    for fault in FAULTS:
        mine = [r for r in results if r["fault"] == fault]
        print(f"{fault:11}", "attempts", [r["attempts"] for r in mine], "seconds", [r["seconds"] for r in mine], "exit", {r["code"] for r in mine},
              (mine[0]["requests"] if fault == "ok" else ""), mine[0]["error"][-160:].replace("\n", " ") if fault in ("ok", "503") else "")


if __name__ == "__main__":
    asyncio.run(main())
