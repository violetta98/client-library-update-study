"""contract.py for a client that first tries HTTPS on a plain address: a TLS greeting gets "400 Bad Request" at once, as from
a normal HTTP server. The server of contract.py leaves it without an answer, so the client waits 10 s per attempt before the measured call."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tool"))
import contract  # noqa: E402


class Reader:
    """Gives back the one byte that was read ahead."""

    def __init__(self, first, reader):
        self.first, self.reader = first, reader

    async def readuntil(self, end):
        first, self.first = self.first, b""
        return first + await self.reader.readuntil(end)

    def __getattr__(self, name):
        return getattr(self.reader, name)


class Server(contract.Server):
    async def handle(self, reader, writer):
        first = await reader.read(1)
        if first == b"\x16":  # TLS
            writer.write(b"HTTP/1.0 400 Bad Request\r\n\r\nClient sent an HTTPS request to an HTTP server.\n")
            writer.close()
        else:
            await super().handle(Reader(first, reader), writer)


contract.Server = Server
contract.main()
