"""Choose the versions of the Node.js, Java and Go libraries and build a small program for each.

The version rule is the one of the Python study: the last patch of every minor line since 2020,
at most the 40 most recent lines. npm resolves dependencies as of one day after the release.
Maven and Go files name exact versions of their dependencies, so no date is needed there.

Usage: python3 prepare.py plan node|java|go [library ...]   write data/versions_LANGUAGE.jsonl
       python3 prepare.py batch node|java|go FILE           build the versions listed in FILE
Output of a build: /envs/LIBRARY/VERSION. The field "variant" names the adapter file that was used.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_LINES = 40
LIMITED = re.compile(r"\b429\b|Too Many Requests", re.I)
FINAL = re.compile(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[.-](?:RELEASE|Final|GA|jre))?(?:\+incompatible)?")


def libraries(language):
    return json.loads((HERE / language / "libraries.json").read_text())


def number(version):
    """A sortable tuple, or None for alpha, beta and other test releases."""
    match = FINAL.fullmatch(version)
    return tuple(int(x or 0) for x in match.groups()) if match else None


def get(url):
    headers = {"User-Agent": "research-fetch/1.0"}
    if "proxy.golang.org" in url:
        headers["Disable-Module-Fetch"] = "true"  # answer from the cache of the proxy; much faster
    request = urllib.request.Request(url, headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode()
        except urllib.error.HTTPError as error:
            if error.code in (404, 410):
                return ""
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise


# Every function below returns {version: (release time, module path or "")}.
def node_releases(library):
    times = json.loads(get("https://registry.npmjs.org/" + library.replace("/", "%2F")))
    alive = times["versions"]
    return {v: (t, "") for v, t in times["time"].items() if v in alive}


def java_releases(library):
    group, artifact = library.split(":")
    page = get(f"https://repo1.maven.org/maven2/{group.replace('.', '/')}/{artifact}/")
    found = re.findall(r'title="([^"]+)/">[^<]*</a>\s+(\d{4}-\d\d-\d\d) (\d\d:\d\d)', page)
    return {v: (f"{day}T{clock}:00", "") for v, day, clock in found}


def go_releases(library, every=False):
    """A new major version of a Go module has its own path, such as .../v2."""
    base = re.sub(r"/v\d+$", "", library)
    paths = [base] + [f"{base}/v{n}" for n in range(2, 130)]

    def versions(path):
        text = get(f"https://proxy.golang.org/{escape(path)}/@v/list")
        return [(path, v) for v in text.split() if number(v)]

    def time_of(item):
        path, version = item
        info = get(f"https://proxy.golang.org/{escape(path)}/@v/{version}.info")
        return version, (json.loads(info)["Time"][:19], path) if info else None

    with ThreadPoolExecutor(16) as pool:
        listed = [item for found in pool.map(versions, paths) for item in found]
        if every:
            return {v: found for v, found in pool.map(time_of, listed) if found}
        last = {}  # the date is needed only for the last patch of each line
        for path, version in sorted(listed, key=lambda item: number(item[1])):
            last[number(version)[:2]] = (path, version)
        return {v: found for v, found in pool.map(time_of, last.values()) if found}


def escape(path):
    return re.sub(r"[A-Z]", lambda m: "!" + m.group().lower(), path)


RELEASES = {"node": node_releases, "java": java_releases, "go": go_releases}


def plan(language, names):
    rows = []
    for library in names or libraries(language):
        lines = {}
        found = {v: x for v, x in RELEASES[language](library).items() if number(v) and x[0] >= "2020"}
        for version in sorted(found, key=number):
            lines[number(version)[:2]] = version
        for version in list(lines.values())[-MAX_LINES:]:
            row = {"library": library, "version": version, "released": found[version][0][:19]}
            if found[version][1]:
                row["module"] = found[version][1]
            rows.append(row)
        print(library, len(lines), "minor lines", flush=True)
    return rows


def run(command, folder, limit=900):
    try:
        done = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=limit)
        return done.returncode == 0, (done.stdout + done.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        return False, "time limit"


def build_node(row, folder):
    settings = libraries("node")[row["library"]]
    (folder / "package.json").write_text('{"private": true}')
    for days in (1, 7):  # a few packages were published before their own dependencies
        limit = datetime.datetime.fromisoformat(row["released"]) + datetime.timedelta(days=days)
        good, log = run(["npm", "install", "--no-audit", "--no-fund", "--ignore-scripts", "--legacy-peer-deps",
                         "--before", limit.strftime("%Y-%m-%dT%H:%M:%SZ"),
                         f"{row['library']}@{row['version']}", *settings.get("extra", [])], folder)
        if good:
            return f"dependencies {days} day" + "s" * (days > 1), ""
    return "", log


def variants(language, library):
    """Adapter files of a library: NAME.java, then NAME.2.java and so on for other public interfaces."""
    name = libraries(language)[library]["file"]
    end = {"java": ".java", "go": ".go"}[language]
    home = HERE / language / "explicit" if os.environ.get("EXPLICIT") else HERE / language
    files = [home / (name + end)] + sorted(home.glob(f"{name}.[0-9]{end}"))
    return [f for f in files if f.exists()]


def build_java(row, folder):
    settings = libraries("java")[row["library"]]
    needs = [f"{row['library']}:{row['version']}", *settings.get("extra", [])]
    for since, more in settings.get("extra_since", []):  # packages needed only from some version on
        if number(row["version"]) >= number(since):
            needs += more
    text = "".join("<dependency><groupId>{}</groupId><artifactId>{}</artifactId><version>{}</version></dependency>".format(
        *(part.replace("VERSION", row["version"]) for part in need.split(":"))) for need in needs)
    (folder / "pom.xml").write_text(
        "<project><modelVersion>4.0.0</modelVersion><groupId>s</groupId><artifactId>s</artifactId>"
        f"<version>1</version><dependencies>{text}</dependencies></project>")
    for pause in (120, 300, 600, 900, 0):
        good, log = run(["mvn", "-q", "-B", "-s", "/study/languages/java/settings.xml", "-Daether.syncContext.named.factory=file-lock",
                         "-Daether.syncContext.named.nameMapper=file-gav", "-U", "dependency:copy-dependencies",
                         "-DoutputDirectory=lib", "-DincludeScope=runtime"], folder)
        if good:
            break
        if not LIMITED.search(log):
            return "", log
        time.sleep(pause)  # Maven Central asks for a slower pace
    else:
        raise SystemExit("rate limit of Maven Central: build this batch again later")
    for source in variants("java", row["library"]):
        shutil.copy(source, folder / "Adapter.java")
        good, log = run(["javac", "-nowarn", "-proc:none", "-cp", "lib/*", "-d", "classes", "Adapter.java",
                         str(HERE / "java" / "Main.java")], folder)
        if good:
            return source.name, ""
    return "", log


def build_go(row, folder):
    for source in variants("go", row["library"]):
        shutil.copy(HERE / "go" / "main.go", folder / "main.go")
        (folder / "adapter.go").write_text(source.read_text().replace("MODULE", row["module"]))
        (folder / "go.mod").write_text(f"module study\n\ngo 1.21\n\nrequire {row['module']} {row['version']}\n")
        extra = libraries("go")[row["library"]].get("extra", [])
        good, log = run(["go", "get", f"{row['module']}@{row['version']}", *extra], folder)
        if good:
            good, log = run(["go", "build", "-p", "4", "-o", "app", "."], folder)
        if good:
            used = subprocess.run(["go", "list", "-m", row["module"]], cwd=folder, capture_output=True, text=True).stdout
            if used.split()[-1:] == [row["version"]]:
                return source.name, ""
            log = "another version was selected: " + used
    return "", log


BUILD = {"node": build_node, "java": build_java, "go": build_go}


def build(language, row):
    folder = Path("/envs") / row["library"].replace("/", "_").replace(":", "_") / row["version"]
    if (folder / ".variant").exists():
        return dict(row, variant=(folder / ".variant").read_text(), error="")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    variant, log = BUILD[language](row, folder)
    if variant:
        (folder / ".variant").write_text(variant)
    return dict(row, variant=variant, error="" if variant else log[-600:])


def main():
    mode, language, *rest = sys.argv[1:]
    if mode == "plan":
        rows = plan(language, rest)
        path = HERE / "data" / f"versions_{language}.jsonl"
        if rest:  # keep the other libraries
            old = [json.loads(line) for line in open(path)] if path.exists() else []
            rows = [r for r in old if r["library"] not in rest] + rows
    else:
        path = rest[0]
        planned = [json.loads(line) for line in open(path)]
        with ThreadPoolExecutor(1 if language == "java" else 2) as pool:
            rows = list(pool.map(lambda row: build(language, row), planned))
        for row in rows:
            if row["error"]:
                print("FAILED", row["library"], row["version"], row["error"][-300:].replace("\n", " "))
    with open(path, "w") as out:
        out.writelines(json.dumps(row) + "\n" for row in rows)
    print(len(rows), "versions")


if __name__ == "__main__":
    main()
