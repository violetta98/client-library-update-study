"""tool/contract.py for the Java projects: the same measurement and the same rules, with the servers and replies of java_run.py.

Usage: python3 java_contract.py PROJECT SIDE OUT.json ACTION CONTRACT.json [options of contract.py]
PROJECT and the program that calls its code come from ../own/java_run.py, the class path from /work/cp-SIDE. The raw measurement goes to OUT.json.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "projects/cases/own"), str(ROOT / "tool"), str(ROOT / "harness")]
import contract  # noqa: E402
import java_run as own  # noqa: E402
import responses  # noqa: E402


def server_for(kind, replies):
    """contract.py gives one normal answer to every request; these projects need several."""
    responses.BODIES["own"] = [(part, value.encode() if isinstance(value, str) else value) for part, value in replies["body"]]
    return lambda fault, method, path, _: kind(fault, method, path, responses.body_for("own"), replies.get("headers", {}))


def command(project, side, kind, program, options):
    """The compiled program, started by a shell that puts SERVICE_URL where the project reads the address."""
    java = own.JAVA.get(project, "/opt/java17/bin/java")
    folder = Path("/tmp/classes-" + side)
    classes = f"{folder}:{Path(f'/work/cp-{side}').read_text().strip()}"
    if "." not in program[0] and not folder.exists():
        source = ROOT / "projects/cases/own" / f"java_{project.replace('-', '_')}" / f"{program[0]}.java"
        subprocess.run([java + "c", "-nowarn", "-d", str(folder), "-cp", classes, str(source)], check=True)
    text = " ".join(f"'{word}'" for word in [java, *own.JVM, *options, "-cp", classes, *program])
    text = text.replace("--keycloak.url=URL'", "--keycloak.url='\"$SERVICE_URL\"")
    if kind is own.DynamoServer:
        if not Path("/tmp/tls").exists():
            Path("/tmp/tls").mkdir()
            subprocess.run(["sh", "-c", f"cd /tmp/tls; openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN={own.AWS_HOST} "
                            f"-addext subjectAltName=DNS:{own.AWS_HOST} -keyout key.pem -out cert.pem; keytool -importcert -noprompt -alias a "
                            "-file cert.pem -keystore trust.p12 -storetype PKCS12 -storepass changeit"], check=True, capture_output=True)
        text = "AWS_ACCESS_KEY_ID=a AWS_SECRET_ACCESS_KEY=b AWS_REGION=us-east-1 exec " + text.replace(" '-cp'", " -Djdk.net.hosts.file=$SERVICE_URL '-cp'", 1)
        return ["sh", "-c", text]
    return ["sh", "-c", "exec " + text]


def main():
    project, side, out, action, file, *more = sys.argv[1:]
    kind, method, path, replies, program, options = own.PROJECTS[project]
    contract.Server = contract.RedisServer = server_for(kind, replies)
    measure = contract.measure

    async def measure_and_save(*arguments):
        result = await measure(*arguments)
        Path(out).write_text(json.dumps(result, indent=1) + "\n")
        return result

    contract.measure = measure_and_save
    redis = ["--redis"] if kind is own.EvoRedis else []
    sys.argv = ["contract.py", action, file, "--method", method, "--path", path, *redis, *more, "--", *command(project, side, kind, program, options)]
    contract.main()


if __name__ == "__main__":
    main()
