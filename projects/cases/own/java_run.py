"""Run a Java project's own code like run_case_full.py, with a server that suits the project.

Usage: python3 java_run.py PROJECT SIDE OUT.json     (inside the container; class paths in /work/cp-SIDE)
The settings of the projects stay as they are; only addresses and dummy credentials are given.
"""
import asyncio
import json
import re
import ssl
import subprocess
import sys
from pathlib import Path

import run_case_full as case
from server import RedisServer, Server

HERE = Path(__file__).resolve().parent
JVM = ["-Xmx220m", "-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC"]
AWS_HOST = "dynamodb.us-east-1.amazonaws.com"


class DynamoServer(Server):
    """The project has no option for the address: Java finds the AWS host name at our server (HTTPS, port 443, one local address per run)."""
    count = 1

    async def start(self):
        DynamoServer.count += 1
        number = DynamoServer.count
        address = f"127.0.0.{number}"
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain("/tmp/tls/cert.pem", "/tmp/tls/key.pem")
        self.server = await asyncio.start_server(self.handle, address, 443, limit=2**20, ssl=context)
        hosts = f"/tmp/tls/hosts-{number}"
        Path(hosts).write_text(f"{address} {AWS_HOST}\n127.0.0.1 localhost\n")
        return hosts

    async def read_request(self, reader):
        method, path, headers = await super().read_request(reader)
        return method, path + "#" + dict(headers).get("x-amz-target", ""), headers  # all operations share one path


class KeycloakServer(Server):
    """The realm exists only after it was created."""

    async def answer(self, writer, method, path, fault):
        created = fault == "ok" and method == "POST" and path.endswith("/admin/realms")
        exists = self.__dict__.get("exists", False)
        self.status = lambda m, p: 201 if created else 404 if re.search(r"/admin/realms/a$", p) and not exists else 200
        await super().answer(writer, method, path, fault)
        self.exists = exists or created


class EvoRedis(RedisServer):
    """One string key."""

    @staticmethod
    def reply(name, words):
        if name == "KEYS":
            return b"*1\r\n$1\r\na\r\n"
        if name == "TYPE":
            return b"+string\r\n"
        return RedisServer.reply(name, words)


TOKEN = {"access_token": "x", "expires_in": 3600, "refresh_expires_in": 3600, "refresh_token": "y", "token_type": "bearer"}
LOGIN = {"success": True, "data": {"token": "t", "masterToken": "m", "parameters": [{"name": "AUTOCOMMIT", "value": True}], "sessionId": 1, "sessionInfo": {}}}
ROWS = {"success": True, "data": {"parameters": [], "rowtype": [{"name": "V", "type": "fixed", "scale": 0, "precision": 1, "nullable": True}], "rowset": [["1"]],
                                  "total": 1, "returned": 1, "queryId": "q", "queryResultFormat": "json", "statementTypeId": 4096}}
PROJECTS = {  # server, method, path, replies, program (or the project's own main class with arguments), Java options
    "data-prepper": (DynamoServer, "POST", r"\.PutItem$", {"body": [["DescribeTable", {"Table": {"TableName": "table", "TableStatus": "ACTIVE"}}], ["", {}]],
                     "headers": {"Content-Type": "application/x-amz-json-1.0"}}, ["DataPrepper"],
                     ["-Djavax.net.ssl.trustStore=/tmp/tls/trust.p12", "-Djavax.net.ssl.trustStorePassword=changeit"]),
    "keycloak-config-cli": (KeycloakServer, "POST", "/admin/realms$", {"body": [["/token", TOKEN], ["GET /auth/admin/realms/a ", {"id": "a", "realm": "a", "enabled": True, "attributes": {}}],
                            ["GET", []], ["", ""]]}, ["de.adorsys.keycloak.config.Application", "--keycloak.url=URL", "--keycloak.password=b", f"--import.file={HERE}/java_keycloak_realm.json"], []),
    "evomaster": (EvoRedis, "KEYS", "", {"body": []}, ["EvoMaster"], []),
    "ontop": (Server, "POST", "/queries/v1/query-request", {"body": [["login-request", LOGIN], ["", ROWS]]}, ["Ontop", f"{HERE}/java_ontop"], []),
    "oxia-client-java": (Server, "POST", "/v1/metrics", {"body": []}, ["io.streamnative.oxia.client.perf.PerfClient"], []),
}
JAVA = {"data-prepper": "/opt/java11/bin/java"}


async def main():
    project, side, out = sys.argv[1:4]
    server, method, path, own, program, options = PROJECTS[project]
    java = JAVA.get(project, "/opt/java17/bin/java")
    classes = f"/tmp/classes:{Path(f'/work/cp-{side}').read_text().strip()}"
    if not "." in program[0]:
        subprocess.run([java + "c", "-nowarn", "-d", "/tmp/classes", "-cp", classes, str(HERE / f"java_{project.replace('-', '_')}" / f"{program[0]}.java")], check=True)
    Path("/tmp/replies.json").write_text(json.dumps(own))
    case.Server = server
    if server is EvoRedis:
        case.FAULTS = ("ok", "reset", "stall", "once_reset")
    if server is DynamoServer:
        Path("/tmp/tls").mkdir()
        subprocess.run(["sh", "-c", f"cd /tmp/tls; openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN={AWS_HOST} -addext subjectAltName=DNS:{AWS_HOST} "
                        "-keyout key.pem -out cert.pem; keytool -importcert -noprompt -alias a -file cert.pem -keystore trust.p12 -storetype PKCS12 -storepass changeit"],
                       check=True, capture_output=True)
    if len(sys.argv) > 4:  # a first look: these faults only
        case.FAULTS = sys.argv[4].split(",")
    # SERVICE_URL is known only to the started process, so a shell puts it where the project reads it.
    text = " ".join(f"'{word}'" for word in [java, *JVM, *options, "-cp", classes, *program]).replace("--keycloak.url=URL'", "--keycloak.url='\"$SERVICE_URL\"")
    if server is DynamoServer:
        text = text.replace(" '-cp'", " -Djdk.net.hosts.file=$SERVICE_URL '-cp'", 1)
    before = "export AWS_ACCESS_KEY_ID=a AWS_SECRET_ACCESS_KEY=b AWS_REGION=us-east-1; " if server is DynamoServer else \
        "export OTEL_EXPORTER_OTLP_ENDPOINT=$SERVICE_URL; " if project == "oxia-client-java" else ""
    sys.argv = ["", "/tmp/replies.json", method, path, out, "--", "sh", "-c", before + "exec " + text]
    await case.main()


if __name__ == "__main__":
    asyncio.run(main())
