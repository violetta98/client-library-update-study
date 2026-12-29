"""Prepare one project with the old and the new library version and run its own tests.

The project is taken as it was on the day the new library version came out; other packages are resolved
as of that day too. Both steps run in a container without secrets; "test" has no network.
Usage: python3 project.py prepare|test JOB.json OUT.json
JOB: language, library, old, new, date, repository
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

WORK = Path("/work")
SIDES = ("old", "new")
SKIP = {"node_modules", ".git", "vendor", "target", "dist", "build", ".venv"}


class Unusable(Exception):
    """The project cannot be used; the text is the reason."""


def run(command, folder, minutes=15, **extra):
    env = {**os.environ, "CI": "true", "HOME": "/root", **extra}
    try:
        done = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, errors="replace", timeout=minutes * 60)
    except subprocess.TimeoutExpired:
        return 124, "time limit"
    return done.returncode, done.stdout + done.stderr


def must(command, folder, reason, **extra):
    code, log = run(command, folder, **extra)
    if code:
        raise Unusable(f"{reason}: {log[-400:]}")
    return log


def manifests(folder, name):
    found = [p for p in folder.rglob(name) if not SKIP & set(p.relative_to(folder).parts)]
    return sorted(found, key=lambda p: (len(p.parts), str(p)))


def checkout(job, folder):
    url = f"https://github.com/{job['repository']}"
    must(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, str(folder)], "/", "clone", GIT_TERMINAL_PROMPT="0")
    commit = must(["git", "rev-list", "-1", f"--before={job['date']}T00:00:00Z", "HEAD"], folder, "history").strip()
    if not commit:
        raise Unusable("the project is younger than the release")
    must(["git", "checkout", "-q", commit], folder, "checkout", GIT_TERMINAL_PROMPT="0")
    return commit


# Python

def python_requirement(folder, library):
    """The line of the project that asks for the library, from pyproject.toml, setup files or requirements."""
    name = re.sub(r"[-_.]+", "[-_.]+", library)
    for pattern in ("pyproject.toml", "setup.py", "setup.cfg", "requirements*.txt"):
        for path in manifests(folder, pattern)[:12]:
            text = path.read_text(errors="replace")
            match = re.search(rf"(?im)^[\s\"']*({name})(\[[^\]]*\])?\s*([<>=!~^][^\"'#;\n]*|)[\"',\s]*(;.*|#.*|)$", text) or \
                re.search(rf"(?i)[\"']({name})(\[[^\]]*\])?\s*([<>=!~][^\"';]*|)[\"';]", text)
            if match:
                return path, match[3].strip()
            poetry = re.search(rf"(?im)^({name})\s*=\s*(?:\{{.*?version\s*=\s*)?[\"']([^\"']+)", text)
            if poetry:
                return path, poetry[2]
    raise Unusable("no direct dependency")


def python_allows(wanted, version):
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version
    if wanted.startswith("^"):
        first = Version(wanted[1:])
        wanted = f">={first},<" + (f"{first.major + 1}" if first.major else f"0.{first.minor + 1}")
    elif re.match(r"~\d", wanted):
        wanted = "~=" + wanted[1:]
    elif re.match(r"\d", wanted):
        wanted = "==" + wanted
    try:
        return SpecifierSet(wanted.replace(" ", "").replace("*", "0") if wanted != "*" and "*" in wanted and "==" not in wanted
                            else wanted if wanted != "*" else "").contains(Version(version))
    except ValueError:
        raise Unusable("range not understood: " + wanted) from None


# Well-known packages that tests import although no file of the project lists them: {module: package}
TEST_TOOLS = {**{n: n for n in ("mock", "pandas", "numpy", "docker", "freezegun", "responses", "httpx", "respx", "moto", "hypothesis", "faker", "parameterized",
                                "aiohttp", "aioresponses", "requests", "boto3", "sqlalchemy", "fastapi", "flask", "django", "pydantic", "anyio", "trio",
                                "jinja2", "tqdm", "toml", "psutil", "scipy", "torch", "nose", "tenacity", "redis", "click", "rich", "aiofiles")},
              "requests_mock": "requests-mock", "yaml": "pyyaml", "PIL": "pillow", "sklearn": "scikit-learn", "bs4": "beautifulsoup4", "vcr": "vcrpy",
              "dotenv": "python-dotenv", "dateutil": "python-dateutil", "git": "GitPython", "jwt": "PyJWT", "pytest_httpx": "pytest-httpx",
              "pytest_httpserver": "pytest-httpserver", "testcontainers": "testcontainers", "factory": "factory-boy", "pkg_resources": "setuptools<81"}


def prepare_python(job, folder):
    path, wanted = python_requirement(folder, job["library"])
    if not all(python_allows(wanted, job[side]) for side in SIDES):
        raise Unusable("range does not allow both versions: " + wanted)
    root = path.parent if (path.parent / "pyproject.toml").exists() or (path.parent / "setup.py").exists() else folder
    if not (list(root.rglob("test_*.py")) or list(root.rglob("*_test.py"))):
        raise Unusable("no tests")
    limit = (datetime.date.fromisoformat(job["date"]) + datetime.timedelta(days=2)).isoformat()
    text = (root / "pyproject.toml").read_text(errors="replace") if (root / "pyproject.toml").exists() else ""
    setup = "".join((root / n).read_text(errors="replace") for n in ("setup.py", "setup.cfg") if (root / n).exists())
    extras = [e for e in ("test", "tests", "testing", "dev", "develop", "all", "async")
              if re.search(rf"(?m)^{e}\s*=\s*\[", text) or re.search(rf"[\"']?{e}[\"']?\s*[:=]\s*[\[\n]", setup)]
    groups = [g for g in ("test", "tests", "testing", "dev") if re.search(rf"(?m)^\[dependency-groups\][^\[]*?^{g}\s*=", text, re.S | re.M)]
    files = [p for p in root.rglob("*.txt") if re.search(r"(test|dev)", str(p.relative_to(root)), re.I) and
             re.search(r"requirements", str(p.relative_to(root)), re.I) and not SKIP & set(p.parts)][:3]
    poetry = re.findall(r"(?m)^\[tool\.poetry\.(?:group\.\w+\.dependencies|dev-dependencies)\]\n((?:[^\[\n].*\n|\n)*)", text)
    more = [m for block in poetry for m in re.findall(r"(?m)^([\w.-]+)\s*=", block) if m != "python"]
    error = ""
    for version in ("3.10", "3.12", "3.13"):
        env = WORK / "env-old"
        shutil.rmtree(env, ignore_errors=True)
        run(["uv", "venv", "-q", "--python", version, str(env)], root)
        (WORK / "pin").write_text(f"{job['library']}=={job['old']}\n")
        base = ["uv", "pip", "install", "-q", "--python", str(env / "bin/python"), "--exclude-newer", limit, "--override", str(WORK / "pin")]
        target = f".[{','.join(extras)}]" if extras else "."
        package = [] if not (text or setup) or ("[project]" not in text and "[tool.poetry]" not in text and not setup) else ["-e", target]
        plain = [str(p) for p in (root / "requirements.txt",) if p.exists()]
        tries = [[*package, *[a for f in files for a in ("-r", str(f))], *[a for f in plain for a in ("-r", f)], *more],
                 [*package, *[a for f in plain for a in ("-r", f)]]]
        for arguments in tries:
            code, error = run([*base, *arguments, "pytest", "pytest-asyncio", "pytest-mock", f"{job['library']}=={job['old']}"], root)
            if not code:
                break
        if not code:
            for group in groups:
                run([*base, "--group", group], root)
            break
    else:
        raise Unusable("install: " + error[-400:])
    for _ in range(4):
        log = run([str(env / "bin/python"), "-m", "pytest", "-q", "--collect-only", "-p", "no:cacheprovider", "--continue-on-collection-errors", "-o", "addopts="],
                  root, 5, PYTHONPATH=f"{root / 'src'}:{root}")[1]
        missing = {TEST_TOOLS[m] for m in re.findall(r"No module named '(\w+)", log) if m in TEST_TOOLS}
        if not missing or run([*base, *missing], root)[0]:
            break
    shutil.copytree(env, WORK / "env-new", symlinks=True)
    for script in (WORK / "env-new/bin").iterdir():
        if script.is_file() and not script.is_symlink() and script.stat().st_size < 100000:
            content = script.read_bytes()
            if content.startswith(b"#!"):
                script.write_bytes(content.replace(b"/env-old/", b"/env-new/"))
    must(["uv", "pip", "install", "-q", "--python", str(WORK / "env-new/bin/python"), "--exclude-newer", limit,
          f"{job['library']}=={job['new']}"], root, "install new")
    for side in SIDES:
        frozen = must(["uv", "pip", "freeze", "--python", str(WORK / f"env-{side}/bin/python")], root, "freeze")
        wanted_line = re.sub(r"[-_.]+", "-", job["library"]).lower() + "==" + job[side]
        if wanted_line not in [re.sub(r"[-_.]+(?=.*==)", "-", l).lower() for l in frozen.splitlines()]:
            raise Unusable("wrong version installed")
        shutil.copytree(folder, WORK / side, symlinks=True)
    return {"root": str(root.relative_to(folder)), "range": wanted, "python": version}


def test_python(job, side, wrap):
    root = WORK / side / job["root"]
    report = WORK / "report.xml"
    report.unlink(missing_ok=True)
    # The project is installed from /work/src; the copy of this side must be imported instead.
    source = [str(root / "src"), str(root)]
    code, log = run([*wrap, str(WORK / f"env-{side}/bin/python"), "-m", "pytest", "-q", "-x", "--maxfail=1000", "-p", "no:cacheprovider",
                     "--continue-on-collection-errors", f"--junitxml={report}", "-o", "addopts="], root,
                    PYTHONPATH=":".join(source), PATH=f"{WORK}/env-{side}/bin:{os.environ['PATH']}")
    return junit([report]), code, log


def junit(paths):
    results = {}
    for path in paths:
        if not path.exists():
            continue
        try:
            cases = ElementTree.parse(path).iter("testcase")
        except ElementTree.ParseError:
            continue
        for case in cases:
            kinds = {child.tag for child in case}
            state = "failed" if kinds & {"failure", "error"} else "skipped" if "skipped" in kinds else "passed"
            results[f"{case.get('classname')}::{case.get('name')}"] = state
    return results


# Node.js

def prepare_node(job, folder):
    for path in manifests(folder, "package.json"):
        try:
            package = json.loads(path.read_text())
        except ValueError:
            continue
        kinds = [k for k in ("dependencies", "devDependencies", "optionalDependencies") if job["library"] in (package.get(k) or {})]
        script = (package.get("scripts") or {}).get("test", "")
        tested = [p for p in path.parent.rglob("*.*") if re.search(r"\.(test|spec)\.\w+$|/test\.[cm]?[jt]sx?$|/(tests?|__tests__)/.*\.[cm]?[jt]sx?$", str(p))
                  and not SKIP & set(p.relative_to(folder).parts)]
        if kinds and tested:
            break
    else:
        raise Unusable("no direct dependency with tests")
    wanted = package[kinds[0]][job["library"]]
    # The runner is named in the package itself or, in a repository with many packages, at its top.
    above = (folder / "package.json").read_text(errors="replace") if (folder / "package.json").exists() else ""
    runner = next((r for text in (script, str(package.get("devDependencies")), above)
                   for r in ("vitest", "jest", "mocha", "ava") if re.search(rf"\b{r}\b", text)), None)
    if not runner and re.search(r"node\b.* --test\b", script):
        runner = "node"
    if not runner:
        raise Unusable("test runner not supported: " + script[:80])
    for side in SIDES:
        # "catalog:" and "workspace:" point to another file. The seven such projects that ran were checked by hand (data/node_ranges.csv).
        if run(["semver", job[side], "-r", wanted], folder)[0]:
            raise Unusable("range does not allow both versions: " + wanted)
    top = folder / "package.json"
    limit = (datetime.date.fromisoformat(job["date"]) + datetime.timedelta(days=2)).isoformat()
    manager = "pnpm" if (folder / "pnpm-lock.yaml").exists() else "npm"
    root = path.parent
    for side in SIDES:
        copy = WORK / side
        shutil.copytree(folder, copy, symlinks=True)
        inner = copy / path.relative_to(folder)
        package[kinds[0]][job["library"]] = job[side]
        inner.write_text(json.dumps(package, indent=2))
        whole = json.loads((copy / "package.json").read_text()) if top.exists() else package
        workspace = path != top and (whole.get("workspaces") or (copy / "pnpm-workspace.yaml").exists())
        place = copy if workspace else inner.parent
        for lock in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb"):
            (place / lock).unlink(missing_ok=True)
        if manager == "pnpm":
            command = ["pnpm", "install", "--no-frozen-lockfile", "--ignore-scripts", "--config.strict-peer-dependencies=false"]
        else:
            command = ["npm", "install", "--ignore-scripts", "--legacy-peer-deps", "--no-audit", "--no-fund", f"--before={limit}"]
        must(command, place, "install " + side)
        installed = run(["node", "-e", "const p=require('path'),f=require('fs');let d=process.cwd();for(;;){const q=p.join(d,'node_modules',"
                         f"'{job['library']}','package.json');if(f.existsSync(q)){{console.log(JSON.parse(f.readFileSync(q)).version);break}}"
                         "if(d==='/')break;d=p.dirname(d)}"], inner.parent)[1].strip()
        if installed != job[side]:
            raise Unusable("wrong version installed: " + installed)
        scripts = package.get("scripts") or {}
        if "build" in scripts:  # some tests need compiled files; a failed build shows up in the tests
            run([manager, "run", "build"], inner.parent, 8)
    return {"root": str(root.relative_to(folder)), "range": wanted, "runner": runner, "manager": manager, "script": script}


def test_node(job, side, wrap):
    root = WORK / side / job["root"]
    report = WORK / "report.json"
    report.unlink(missing_ok=True)
    if job["runner"] == "node":  # the test runner of Node.js itself: the project's own command with another report
        report = WORK / "report.xml"
        report.unlink(missing_ok=True)
        part = next(p for p in re.split(r"&&|;", job["script"]) if re.search(r"node\b.* --test\b", p))
        part = part.replace("--test", f"--test --test-reporter=junit --test-reporter-destination={report}", 1)
        code, log = run([*wrap, "sh", "-c", part], root, PATH=f"{root}/node_modules/.bin:{os.environ['PATH']}")
        return junit([report]), code, log
    place = next((str(p / "node_modules/.bin" / job["runner"]) for p in (root, *root.parents) if (p / "node_modules/.bin" / job["runner"]).exists()), None)
    if not place:
        return {}, 127, job["runner"] + " is not installed"
    command = {"vitest": ["", "vitest", "run", "--reporter=json", f"--outputFile={report}"],
               "jest": ["", "jest", "--json", f"--outputFile={report}", "--forceExit"],
               "mocha": ["", "mocha", "--exit", "--reporter", "json", "--reporter-option", f"output={report}"],
               "ava": ["", "ava", "--tap"]}[job["runner"]]
    code, log = run([*wrap, place, *command[2:]], root)
    results = {}
    if job["runner"] == "ava":
        for state, name, mark in re.findall(r"(?m)^(ok|not ok) \d+ - (.*?)( # (?:SKIP|TODO).*)?$", log):
            results[name] = "skipped" if mark else "passed" if state == "ok" else "failed"
    if report.exists():
        data = json.loads(report.read_text() or "{}")
        for file in data.get("testResults", []):
            name = os.path.relpath(file["name"], root)
            for test in file["assertionResults"]:
                results[f"{name}::{test['fullName']}"] = {"passed": "passed", "failed": "failed"}.get(test["status"], "skipped")
        for state, key in (("passed", "passes"), ("failed", "failures"), ("skipped", "pending")):
            for test in data.get(key) or []:
                results[test["fullTitle"]] = state
    return results, code, log


# Java (Maven)

def same_numbers(version, texts, old):
    """Some lists of versions (Google, Azure) have numbers of their own; then they do not set this library's version."""
    name = re.fullmatch(r"\$\{(.+)\}", version)
    if name:
        found = next((m for t in texts.values() for m in re.findall(rf"<{re.escape(name[1])}>\s*(.*?)\s*</", t)), "")
        version = found
    return version.split(".")[0] == old.split(".")[0]


def prepare_java(job, folder):
    group, artifact = job["library"].split(":")
    if not (folder / "pom.xml").exists():
        if (folder / "gradlew").exists():
            return prepare_gradle(job, folder, group, artifact)
        raise Unusable("not a Maven or Gradle project")
    place = managed = None
    poms = manifests(folder, "pom.xml")
    texts = {p: p.read_text(errors="replace") for p in poms}
    pattern = re.compile(rf"<dependency>(?:(?!</dependency>).)*?<groupId>\s*{re.escape(group)}\s*</groupId>\s*"
                         rf"<artifactId>\s*{re.escape(artifact)}\s*</artifactId>(?:(?!</dependency>).)*?</dependency>", re.S)
    for path, text in texts.items():
        for match in pattern.finditer(text):
            version = re.search(r"<version>\s*(.*?)\s*</version>", match[0])
            if version:
                place = path, match, version[1]
            else:
                managed = managed or (path, match)
    if not place and managed:  # the version comes from a list of versions (BOM) of the same vendor or from a parent project
        bom = re.compile(rf"<dependency>(?:(?!</dependency>).)*?<groupId>\s*{re.escape(group)}\s*</groupId>(?:(?!</dependency>).)*?"
                         rf"<version>\s*([^<]*?)\s*</version>(?:(?!</dependency>).)*?<scope>\s*import\s*</scope>(?:(?!</dependency>).)*?</dependency>", re.S)
        place = next(((p, m, m[1]) for p, t in texts.items() for m in bom.finditer(t) if same_numbers(m[1], texts, job["old"])), None)
        if not place and group == "software.amazon.awssdk":
            raise Unusable("version set by a list outside the project")  # its parts must all have one version
    if not place and not managed:
        raise Unusable("no direct dependency")
    if not place:
        path, match = managed
        old_text = match[0]
        for side in SIDES:
            shutil.copytree(folder, WORK / side, symlinks=True)
            line = old_text.replace("</artifactId>", f"</artifactId><version>{job[side]}</version>", 1)
            (WORK / side / path.relative_to(folder)).write_text(texts[path].replace(old_text, line))
        return build_java(job, folder, group, artifact, "set by a parent project")
    path, match, version = place
    edits = {}
    name = re.fullmatch(r"\$\{(.+)\}", version)
    if name:
        for other, text in texts.items():
            tag = re.escape(name[1])
            if re.search(rf"<{tag}>.*?</{tag}>", text):
                edits[other] = lambda t, v, tag=tag: re.sub(rf"(<{tag}>).*?(</{tag}>)", rf"\g<1>{v}\g<2>", t)
                version = re.search(rf"<{tag}>\s*(.*?)\s*</{tag}>", text)[1]
        if not edits:
            raise Unusable("version property not found")
    else:
        edits[path] = lambda t, v: t.replace(match[0], match[0].replace(f"<version>{version}</version>", f"<version>{v}</version>"))
    for side in SIDES:
        shutil.copytree(folder, WORK / side, symlinks=True)
        for file, change in edits.items():
            (WORK / side / file.relative_to(folder)).write_text(change(texts[file], job[side]))
    return build_java(job, folder, group, artifact, version)


def build_java(job, folder, group, artifact, version):
    """Compile the modules that use the library, with the first Java version that works."""
    users = [p.parent for p in manifests(folder, "pom.xml")
             if re.search(rf"<artifactId>\s*{re.escape(artifact)}\s*</artifactId>", p.read_text(errors="replace")) and
             any((p.parent / "src/test").rglob("*.java"))]
    if not users:
        raise Unusable("no tests in the modules that use the library")
    modules = ["-pl", ",".join(str(u.relative_to(folder)) for u in users[:3]), "-am"] if folder not in users else []
    errors = ""
    for java in ("17", "21", "11", "8"):
        home = {"JAVA_HOME": f"/opt/java{java}"} if java != "21" else {}
        code, log = run([*MAVEN, "test", *modules, "-Dtest=NoSuchTestAtAll", "-DfailIfNoTests=false", "-Dsurefire.failIfNoSpecifiedTests=false"],
                        WORK / "old", 12, **home)
        missing = re.search(r"Could not find the selected project in the reactor: (\S+)", log)
        if code and missing:  # this module is not part of the normal build
            users = [u for u in users if str(u.relative_to(folder)) != missing[1]]
            if not users:
                raise Unusable("the module is not part of the build")
            modules = ["-pl", ",".join(str(u.relative_to(folder)) for u in users[:3]), "-am"]
            code, log = run([*MAVEN, "test", *modules, "-Dtest=NoSuchTestAtAll", "-DfailIfNoTests=false", "-Dsurefire.failIfNoSpecifiedTests=false"],
                            WORK / "old", 12, **home)
        if not code:
            break
        errors = errors or " ".join([line for line in log.splitlines() if line.startswith("[ERROR]")][:4])[:600] or log[-300:]
        if not re.search(r"invalid (target|source) release|release version|class file (has wrong )?version|Unsupported|lombok|TypeTag|"
                         r"InaccessibleObject|IllegalAccess|does not exist|JDK|Java version|Fatal error compiling|NoSuchField|tools\.jar", log):
            raise Unusable("build old: " + errors)
    else:
        raise Unusable("build old: " + errors)
    must([*MAVEN, "test", *modules, "-Dtest=NoSuchTestAtAll", "-DfailIfNoTests=false", "-Dsurefire.failIfNoSpecifiedTests=false"],
         WORK / "new", "build new", minutes=12, **home)
    # Maven fetches its test runner only when a test really runs: start the smallest test class of each module once.
    small = [min((p for p in (u / "src/test").rglob("*Test*.java")), key=lambda p: p.stat().st_size, default=None) for u in users[:3]]
    for side in SIDES:
        run([*MAVEN, "test", *modules, "-Dtest=" + ",".join(p.stem for p in small if p), "-DfailIfNoTests=false",
             "-Dsurefire.failIfNoSpecifiedTests=false", "-Dmaven.test.failure.ignore=true"], WORK / side, 8, **home)
    for side in SIDES:
        listed = run([m for m in MAVEN if m != "-q"] + ["test-compile", "dependency:list", *modules, f"-DincludeGroupIds={group}"], WORK / side, **home)[1]
        if f":{artifact}:jar:{job[side]}:" not in listed:
            raise Unusable("wrong version installed: " + " ".join(re.findall(rf":{re.escape(artifact)}:jar:[^:]+", listed)[:2]))
    return {"root": ".", "range": version, "modules": modules, "java": java}


MAVEN = ["mvn", "-B", "-q", "-s", "/settings.xml", "-Dcheckstyle.skip", "-Denforcer.skip", "-Drat.skip", "-Dspotbugs.skip", "-Dpmd.skip", "-Djacoco.skip",
         "-Dmaven.javadoc.skip", "-Dgpg.skip", "-Dlicense.skip", "-Dspotless.check.skip", "-Dimpsort.skip", "-Dformatter.skip", "-Dfrontend.skip", "-Dskip.yarn", "-Dskip.npm", "-Dair.check.skip-all"]


# Gradle: a start script sets the version of the library, the files of the project stay as they are.
GRADLE_VERSION = """allprojects { configurations.configureEach { resolutionStrategy.force '%s:%s' } }
"""
GRADLE_REMOVE = """allprojects { configurations.matching { it.name == 'testRuntimeClasspath' }.configureEach { exclude group: '%s', module: '%s' } }
"""


def gradle(side, java, minutes, *arguments, wrap=()):
    extra = {"GRADLE_USER_HOME": str(WORK / "gradle"), **({"JAVA_HOME": f"/opt/java{java}"} if java != "21" else {})}
    return run([*wrap, "sh", "./gradlew", "--no-daemon", "--console=plain", "-I", f"/work/{side}.gradle", *arguments], WORK / side, minutes, **extra)


def prepare_gradle(job, folder, group, artifact):
    if any(p.exists() and re.search(r"com\.android\.(application|library)", p.read_text(errors="replace")) for p in
           (folder / "build.gradle", folder / "build.gradle.kts", folder / "gradle/libs.versions.toml")):
        raise Unusable("Android project")
    aliases = [artifact]  # in a version catalog the library has a short name
    catalog = folder / "gradle/libs.versions.toml"
    if catalog.exists():
        aliases += [re.sub(r"[-_]", ".", a) for a in re.findall(rf"(?m)^([\w.-]+)\s*=.*{re.escape(group)}[:\"'].*{re.escape(artifact)}[\"':]", catalog.read_text())]
    names = re.compile("|".join(rf"{re.escape(a)}\b" for a in aliases))
    users = [p.parent for p in manifests(folder, "build.gradle") + manifests(folder, "build.gradle.kts")
             if names.search(p.read_text(errors="replace")) and any((p.parent / "src/test").rglob("*.*"))]
    if not users:
        raise Unusable("no direct dependency in a module with tests")
    paths = [":" + str(u.relative_to(folder)).replace("/", ":") + ":" if u != folder else ":" for u in users[:3]]
    for side in SIDES:
        shutil.copytree(folder, WORK / side, symlinks=True)
        (WORK / f"{side}.gradle").write_text(GRADLE_VERSION % (job["library"], job[side]))
    for java in ("17", "21", "11", "8"):
        code, log = gradle("old", java, 15, *[p + "testClasses" for p in paths])
        if not code:
            break
        if not re.search(r"Unsupported class file|JVM|Java|toolchain|class file|release version|source release|invalid target", log):
            raise Unusable("build old: " + log[-400:])
    else:
        raise Unusable("build old: " + log[-400:])
    code, log = gradle("new", java, 15, *[p + "testClasses" for p in paths])
    if code:
        raise Unusable("build new: " + log[-400:])
    for side in SIDES:
        log = gradle(side, java, 10, paths[0] + "dependencyInsight", "--configuration", "testRuntimeClasspath", "--dependency", job["library"])[1]
        if f"{job['library']}:{job[side]}" not in log:
            raise Unusable("wrong version installed: " + log[-200:])
        # Also fetches what the test tasks need at run time.
        gradle(side, java, 10, *[a for p in paths for a in (p + "test", "--tests", "NoSuchTestAtAll")], "--continue")
    return {"root": ".", "range": "gradle", "modules": paths, "java": java, "build": "gradle"}


def test_gradle(job, side, remove=False):
    root = WORK / side
    for old in root.rglob("test-results/*/*.xml"):
        old.unlink()
    if remove:
        with open(WORK / f"{side}.gradle", "a") as script:
            script.write(GRADLE_REMOVE % tuple(job["library"].split(":")))
    code, log = gradle(side, job["java"], 20, "--offline", "--continue", *[p + "cleanTest" for p in job["modules"]], *[p + "test" for p in job["modules"]])
    return junit(root.rglob("test-results/*/TEST-*.xml")), code, log


def test_java(job, side, wrap, more=()):
    if job.get("build") == "gradle":
        return test_gradle(job, side, bool(more))
    root = WORK / side
    for old in root.rglob("surefire-reports/*.xml"):
        old.unlink()
    home = {"JAVA_HOME": f"/opt/java{job['java']}"} if job["java"] != "21" else {}
    code, log = run([*wrap, *MAVEN, "-o", "test", *[m for m in job["modules"] if m != "-am"], *(["-am"] if job["modules"] else []),
                      "-Dmaven.test.failure.ignore=true", *more], root, 20, **home)
    return junit(root.rglob("surefire-reports/TEST-*.xml")), code, log


# Go

def prepare_go(job, folder):
    for path in manifests(folder, "go.mod"):
        match = re.search(rf"(?m)^\s*(?:require\s+)?{re.escape(job['module'])}\s+(v\S+)(.*)$", path.read_text(errors="replace"))
        if match and "indirect" not in match[2]:
            break
    else:
        raise Unusable("no direct dependency")
    root = path.parent
    if not list(root.rglob("*_test.go")):
        raise Unusable("no tests")
    for side in SIDES:
        shutil.copytree(folder, WORK / side, symlinks=True)
        inner = WORK / side / root.relative_to(folder)
        shutil.rmtree(inner / "vendor", ignore_errors=True)
        must(["go", "get", f"{job['module']}@{job[side]}"], inner, "get " + side, GOFLAGS="-mod=mod", GOWORK="off")
        if must(["go", "list", "-m", "-f", "{{.Version}}", job["module"]], inner, "list", GOFLAGS="-mod=mod", GOWORK="off").split()[-1] != job[side]:
            raise Unusable("wrong version installed: the project needs a newer one")
        if side == "old":
            packages = sorted(go_needs(dict(job, root=str(root.relative_to(folder))), GOFLAGS="-mod=mod"))
            if not packages:
                raise Unusable("no tests in the packages that use the library")
        run(["go", "test", "-count=1", "-vet=off", "-run", "NoSuchTestAtAll", *packages], inner, 20, GOFLAGS="-mod=mod", GOWORK="off")
    return {"root": str(root.relative_to(folder)), "range": match[1], "packages": packages}


def test_go(job, side, wrap):
    code, log = run([*wrap, "go", "test", "-count=1", "-vet=off", "-json", "-timeout", "10m", *job["packages"]], WORK / side / job["root"], 20,
                    GOFLAGS="-mod=mod", GOWORK="off", GOPROXY="off", GOSUMDB="off")
    results = {}
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("Test") and event.get("Action") in ("pass", "fail", "skip"):
            results[f"{event['Package']}::{event['Test']}"] = {"pass": "passed", "fail": "failed", "skip": "skipped"}[event["Action"]]
    return results, code, log


# Control: every new network connection of the tests is refused, so tests that really connect must fail.
NO_CONNECT = ["strace", "-f", "-qq", "--seccomp-bpf", "-o", "/dev/null", "-e", "trace=connect", "-e", "inject=connect:error=ECONNREFUSED"]


def remove_library(job, side):
    """Control: the library is gone, so tests that need it must fail."""
    root = WORK / side
    if job["language"] == "python":
        names = must([str(WORK / f"env-{side}/bin/python"), "-c", "import importlib.metadata as m,sys\n"
                      f"for f in m.distribution('{job['library']}').files or []: print(f.locate())"], "/", "files")
        for name in names.splitlines():
            if name.endswith(".py"):
                Path(name).write_text("raise ImportError('library removed on purpose')\n")
    elif job["language"] == "node":
        for path in [root, *(root / job["root"]).parents, root / job["root"]]:
            target = path / "node_modules" / job["library"]
            if target.exists():
                shutil.rmtree(target.resolve())


def go_needs(job, **network):
    """Go: packages with tests that import the library, directly or through other packages."""
    log = run(["go", "list", "-mod=mod", "-test", "-deps", "-f", "{{.ImportPath}} {{join .Deps \" \"}}", "./..."],
              WORK / "old" / job["root"], GOWORK="off", **(network or {"GOPROXY": "off", "GOSUMDB": "off"}))[1]
    needing = set()
    for line in log.splitlines():
        package, *deps = line.split(" ")
        if package.endswith(".test") and any(d == job["module"] or d.startswith(job["module"] + "/") for d in deps):
            needing.add(package.removesuffix(".test"))
    return needing


def main():
    step, job_file, out = sys.argv[1:]
    job = json.loads(Path(job_file).read_text())
    language = job["language"]
    if step == "prepare":
        folder = WORK / "src"
        try:
            job["commit"] = checkout(job, folder)
            job.update(globals()[f"prepare_{language}"](job, folder))
            job["usable"] = True
        except Unusable as error:
            job.update(usable=False, reason=str(error))
        Path(out).write_text(json.dumps(job))
        return
    runs = []
    test = globals()[f"test_{language}"]
    plan = [("old", "plain"), ("new", "plain")] * 3 + [("old", "no connection"), ("new", "no connection"), ("old", "no library")]
    if job.get("repeats"):  # more repetitions of the tests
        plan = [("old", "plain"), ("new", "plain")] * job["repeats"]
    for side, kind in plan:
        if kind == "plain" and len(runs) == 1 and not any(v == "passed" for v in runs[0]["results"].values()):
            break  # no test of the project works here
        if kind == "no connection" and job.get("build") == "gradle":
            continue  # Gradle itself talks to its test processes over connections, so this control cannot be made
        if kind == "no library":
            if language == "go":
                needing = go_needs(job)
                runs.append({"side": side, "kind": kind, "code": 0, "log": "import graph", "results": {
                    t: "failed" if t.split("::")[0] in needing else s for t, s in runs[0]["results"].items()}})
                continue
            if language == "java":
                results, code, log = test_java(job, side, [], [f"-Dmaven.test.dependency.excludes={job['library']}"])
                runs.append({"side": side, "kind": kind, "code": code, "results": results, "log": log[-1500:]})
                continue
            remove_library(job, side)
        results, code, log = test(job, side, NO_CONNECT if kind == "no connection" else [])
        runs.append({"side": side, "kind": kind, "code": code, "results": results, "log": log[-(8000 if job.get("repeats") else 1500):]})
        Path(out).write_text(json.dumps({**job, "runs": runs}))
    Path(out).write_text(json.dumps({**job, "runs": runs}))


if __name__ == "__main__":
    main()
