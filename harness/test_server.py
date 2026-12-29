"""Tests of the harness itself, with clients whose behaviour is known."""
import asyncio
import subprocess
import sys

import pytest

from server import RedisServer, Server

CLIENT = """
import sys, urllib3
retries = urllib3.Retry(total=int(sys.argv[2]), backoff_factor=0, status_forcelist=[503, 429],
                        respect_retry_after_header=False)
http = urllib3.PoolManager(timeout=float(sys.argv[3]), retries=retries)
if len(sys.argv) > 4:
    http.request("GET", sys.argv[1] + "/version")
http.request("GET", sys.argv[1] + "/item")
"""


def call(fault, retries, timeout=2, preflight=False):
    async def main():
        server = Server(fault, "GET", "^/item")
        url = await server.start()
        extra = ["preflight"] if preflight else []
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-c", CLIENT, url, str(retries), str(timeout), *extra,
            stderr=subprocess.DEVNULL)
        code = await process.wait()
        server.stop()
        return server, code
    return asyncio.run(main())


@pytest.mark.parametrize("fault", ["503", "429_ra", "reset", "stall"])
@pytest.mark.parametrize("retries", [0, 2])
def test_attempts_are_counted(fault, retries):
    server, code = call(fault, retries, timeout=0.5)
    assert len(server.attempts()) == retries + 1
    assert code != 0


def test_ok():
    server, code = call("ok", 3)
    assert (len(server.attempts()), code) == (1, 0)


@pytest.mark.parametrize("retries,code", [(0, 1), (1, 0)])
def test_once_reset(retries, code):
    server, result = call("once_reset", retries)
    assert (len(server.attempts()), result) == (retries + 1, code)


def test_service_request_is_separate_and_healthy():
    server, _ = call("reset", 0, preflight=True)
    assert len(server.requests) == 2
    assert len(server.attempts()) == 1


@pytest.mark.parametrize("fault,attempts,answers", [("ok", 1, 1), ("reset", 2, 0), ("once_reset", 2, 1)])
def test_redis_protocol(fault, attempts, answers):
    async def main():
        server = RedisServer(fault, "INCR", "")
        url = await server.start()
        got = 0
        for _ in range(attempts):
            reader, writer = await asyncio.open_connection("127.0.0.1", int(url.rsplit(":", 1)[1]))
            writer.write(b"*2\r\n$4\r\nINCR\r\n$1\r\na\r\n")
            try:
                got += (await reader.readline()) == b":1\r\n"
            except ConnectionError:
                pass
            writer.close()
        server.stop()
        return len(server.attempts()), got
    assert asyncio.run(main()) == (attempts, answers)
