"""Local HTTP server that records every request and injects one fault.

Faults: ok, 503, 429_ra (429 with Retry-After: 2), reset (read the request,
then drop the connection), stall (read the request, never answer),
once_reset (reset only the first matching request).
Only requests of the measured operation get the fault. Service requests, such
as a version check, are answered normally and counted separately.
"""
import asyncio
import json
import os
import re
import socket
import ssl
import struct
import time

FAULTS = ("ok", "503", "429_ra", "reset", "stall", "once_reset")


class Server:
    def __init__(self, fault="ok", method=".*", path=".*", body=b"{}", headers=None, status=None):
        self.fault = fault
        self.method = method
        self.path = path
        self.body = body
        self.headers = headers or {}
        self.status = status or (lambda method, path: 200)
        self.requests = []
        self.connections = 0

    async def start(self):
        secure = None
        if os.environ.get("HTTPS"):  # check: the same over HTTPS, see https_check.sh
            secure = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
            secure.load_cert_chain("/study/data/tls/server.pem", "/study/data/tls/server.key")
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0, limit=2**20, ssl=secure)
        self.port = self.server.sockets[0].getsockname()[1]
        return f"{'https' if secure else 'http'}://127.0.0.1:{self.port}"

    def stop(self):
        self.server.close()

    def is_operation(self, method, path):
        return bool(re.fullmatch(self.method, method) and re.search(self.path, path))

    def attempts(self):
        return [r for r in self.requests if r["operation"]]

    async def read_request(self, reader):
        head = await reader.readuntil(b"\r\n\r\n")
        lines = head.decode("latin1").split("\r\n")
        method, path, _ = lines[0].split(" ", 2)
        pairs = [line.split(":", 1) for line in lines[1:] if ":" in line]
        headers = [[k.strip().lower(), v.strip()] for k, v in pairs]
        return method, path, headers

    async def read_body(self, reader, headers):
        if "content-length" in headers:
            return await reader.readexactly(int(headers["content-length"]))
        body = b""
        if "chunked" in headers.get("transfer-encoding", ""):
            while True:
                size = int((await reader.readline()).split(b";")[0], 16)
                chunk = await reader.readexactly(size + 2)
                if size == 0:
                    break
                body += chunk[:-2]
        return body

    async def handle(self, reader, writer):
        self.connections += 1
        connection = self.connections
        try:
            while True:
                method, path, headers = await self.read_request(reader)
                lookup = dict(headers)
                if lookup.get("expect", "").lower() == "100-continue":
                    writer.write(b"HTTP/1.1 100 Continue\r\n\r\n")
                body = await self.read_body(reader, lookup)
                operation = self.is_operation(method, path)
                self.requests.append({
                    "time": time.time(), "connection": connection, "method": method,
                    "path": path, "headers": headers,
                    "body": body[:20000].decode("latin1"), "operation": operation,
                })
                fault = self.fault if operation else "ok"
                if fault == "once_reset":
                    fault = "reset" if len(self.attempts()) == 1 else "ok"
                if fault == "reset":
                    # Linger 0 makes close() send a TCP reset.
                    writer.get_extra_info("socket").setsockopt(
                        socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                    writer.transport.abort()
                    return
                if fault == "stall":
                    await reader.read()  # returns when the client gives up
                    return
                self.current = headers, body
                await self.answer(writer, method, path, fault)
        except (asyncio.IncompleteReadError, ConnectionError, ValueError):
            pass
        finally:
            writer.close()

    async def answer(self, writer, method, path, fault):
        headers = {"Content-Type": "application/json"}
        if fault == "ok":
            status, body = f"{self.status(method, path)} OK", self.body
            headers.update(self.headers)
            if callable(body):
                body = body(method, path)
        else:
            status = {"503": "503 Service Unavailable", "429_ra": "429 Too Many Requests"}[fault]
            body = b'{"error":{"message":"injected","type":"injected"}}'
            if os.environ.get("RICH_ERRORS"):  # check: the same with the fields that real services add
                code = int(fault[:3])
                reason, name = ("backendError", "UNAVAILABLE") if code == 503 else ("rateLimitExceeded", "RESOURCE_EXHAUSTED")
                body = json.dumps({"error": {"code": code, "message": "injected", "status": name, "type": "injected",
                                             "errors": [{"domain": "global", "reason": reason, "message": "injected"}]},
                                   "code": code, "message": "injected", "retry_after": 2}).encode()
            if fault == "429_ra":
                headers["Retry-After"] = "2"
        headers["Content-Length"] = str(len(body))
        text = "".join(f"{k}: {v}\r\n" for k, v in headers.items())
        writer.write(f"HTTP/1.1 {status}\r\n{text}\r\n".encode())
        if method != "HEAD":
            writer.write(body)
        await writer.drain()


PlainServer = Server


def trust():
    """Variables that make a client accept the certificate of the HTTPS check."""
    if not os.environ.get("HTTPS"):
        return {}
    bundle, store = "/study/data/tls/bundle.pem", "/study/data/tls/trust.p12"
    names = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "AWS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS")
    return {**{name: bundle for name in names}, "JAVA_TOOL_OPTIONS":
            f"-Djavax.net.ssl.trustStore={store} -Djavax.net.ssl.trustStoreType=PKCS12 -Djavax.net.ssl.trustStorePassword=changeit"}


class RedisServer(Server):
    """The same faults for the Redis protocol. A reset happens after the command was received."""

    async def handle(self, reader, writer):
        self.connections += 1
        connection = self.connections
        try:
            while True:
                count = int((await reader.readuntil(b"\r\n"))[1:])
                words = []
                for _ in range(count):
                    size = int((await reader.readuntil(b"\r\n"))[1:])
                    words.append((await reader.readexactly(size + 2))[:-2].decode("latin1"))
                name = words[0].upper()
                operation = self.is_operation(name, "")
                self.requests.append({"time": time.time(), "connection": connection, "method": name, "path": "",
                                      "headers": [], "body": " ".join(words[1:]), "operation": operation})
                fault = self.fault if operation else "ok"
                if fault == "once_reset":
                    fault = "reset" if len(self.attempts()) == 1 else "ok"
                if fault == "reset":
                    writer.get_extra_info("socket").setsockopt(
                        socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                    writer.transport.abort()
                    return
                if fault == "stall":
                    await reader.read()
                    return
                writer.write(await self.respond(connection, name, words))
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError, ValueError):
            pass
        finally:
            writer.close()

    async def respond(self, connection, name, words):
        return self.reply(name, words)

    @staticmethod
    def reply(name, words):
        if name == "GET":
            return b"$1\r\na\r\n"
        if name in ("INCR", "INCRBY"):
            return b":1\r\n"
        if name == "HELLO":
            new = words[1:2] == ["3"]
            pairs = [("server", "redis"), ("version", "7.4.0"), ("proto", 3 if new else 2), ("id", 1),
                     ("mode", "standalone"), ("role", "master")]
            out = (b"%7\r\n" if new else b"*14\r\n")
            for key, value in pairs:
                out += f"${len(key)}\r\n{key}\r\n".encode()
                out += f":{value}\r\n".encode() if isinstance(value, int) else f"${len(value)}\r\n{value}\r\n".encode()
            return out + b"$7\r\nmodules\r\n*0\r\n"
        return b"+OK\r\n"


class Proxy(Server):
    """Passes requests on to a real server (REAL=name:port) and injects the same faults."""

    async def answer(self, writer, method, path, fault):
        if fault != "ok":
            return await PlainServer.answer(self, writer, method, path, fault)
        headers, body = self.current
        reader, upstream = await asyncio.open_connection(*os.environ["REAL"].split(":"), limit=2**24)
        kept = [f"{k}: {v}" for k, v in headers if k not in ("connection", "content-length", "transfer-encoding", "expect", "upgrade", "http2-settings")]
        if body or method in ("POST", "PUT"):
            kept.append(f"content-length: {len(body)}")
        upstream.write("\r\n".join([f"{method} {path} HTTP/1.1", *kept, "connection: close", "\r\n"]).encode("latin1") + body)
        reply = await reader.read()
        upstream.close()
        head, _, rest = reply.partition(b"\r\n\r\n")
        head = re.sub(rb"(?i)\r\nconnection: close", b"", head)
        writer.write(head + b"\r\n\r\n" + rest)
        await writer.drain()


PlainRedis = RedisServer


class RedisProxy(RedisServer):
    """The same for Redis."""

    async def handle(self, reader, writer):
        number = self.connections + 1
        try:
            await PlainRedis.handle(self, reader, writer)
        finally:
            if number in self.__dict__.get("links", {}):
                self.links.pop(number)[1].close()

    async def respond(self, connection, name, words):
        links = self.__dict__.setdefault("links", {})
        if connection not in links:
            links[connection] = await asyncio.open_connection(*os.environ["REAL"].split(":"))
        reader, upstream = links[connection]
        upstream.write(f"*{len(words)}\r\n".encode() + b"".join(f"${len(w)}\r\n".encode() + w.encode("latin1") + b"\r\n" for w in words))
        return await self.one_reply(reader)

    async def one_reply(self, reader):
        line = await reader.readuntil(b"\r\n")
        kind, size = line[:1], line[1:-2]
        if kind in b"$=!" and int(size) >= 0:
            return line + await reader.readexactly(int(size) + 2)
        if kind in b"*~>%" and int(size) >= 0:
            for _ in range(int(size) * (2 if kind == b"%" else 1)):
                line += await self.one_reply(reader)
        return line


if os.environ.get("REAL"):
    Server, RedisServer = Proxy, RedisProxy
