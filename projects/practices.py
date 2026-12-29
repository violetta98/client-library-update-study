"""Read many projects without running them: how do they protect themselves against a changed client?

For each project: does it set a waiting limit and retries in the files that use the library, does a test cover a
network failure, is the version fixed, is there a lock file, and does a bot update it?
Usage: python3 practices.py LANGUAGE HOW_MANY     Input: ../data/projects_LANGUAGE.jsonl, ../data/LANGUAGE_confirmed.csv
Output: ../data/practices_LANGUAGE.jsonl
"""
import csv
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = {"python": {".py"}, "node": {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".mts", ".cts"}, "java": {".java", ".kt"}, "go": {".go"}}
MANIFESTS = {"python": ("pyproject.toml", "setup.py", "setup.cfg", "requirements*.txt"), "node": ("package.json",),
             "java": ("pom.xml", "build.gradle", "build.gradle.kts", "libs.versions.toml"), "go": ("go.mod",)}
LOCKS = ("poetry.lock", "uv.lock", "Pipfile.lock", "pdm.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "go.sum", "gradle.lockfile")
BOTS = (".github/dependabot.yml", ".github/dependabot.yaml", "renovate.json", "renovate.json5", ".renovaterc", ".renovaterc.json",
        ".github/renovate.json", ".github/renovate.json5")
SKIP = {"node_modules", ".git", "vendor", "dist", "build", "target", "third_party", "benchmark", "benchmarks", "examples", "example", "docs"}
LIMIT = re.compile(r"time_?out|deadline|AbortSignal|abort_?signal", re.I)
RETRY = re.compile(r"retr(y|ies|ying)|max_?attempts|back_?off|tenacity", re.I)
TEST = re.compile(r"(^|/)(tests?|__tests__|spec|testing)(/|$)|(^|/)test_|_test\.|\.(test|spec)\.|Tests?\.(java|kt)$", re.I)
FAILURE = re.compile(r"\b50[0234]\b|\b429\b|ConnectionError|ConnectError|ECONNRE|ETIMEDOUT|TimeoutE(rror|xception)|SocketTimeout|"
                     r"SocketPolicy|DisconnectAt|connection (was )?(reset|refused|closed)|context\.DeadlineExceeded|StatusServiceUnavailable|"
                     r"InternalServerError|ServiceUnavailable|IOException\(", re.I)


def used_as(language, library):
    """Regular expression for the lines that import the library."""
    if language == "node":
        return re.compile(rf"""(from|require\(|import\()\s*['"]{re.escape(library)}(/[^'"]*)?['"]|import ['"]{re.escape(library)}""")
    if language == "go":
        return re.compile(rf'"{re.escape(library)}(/[^"]*)?"')
    names = set()
    if language == "java":
        for path in (HERE.parent / "languages/java").glob("*.java"):
            if path.name.split(".")[0] == library.replace(":", "_").replace(".", "_").replace("-", "_") or library.split(":")[1] in path.name:
                names |= set(re.findall(r"(?m)^import (?:static )?((?:\w+\.){2,3})", path.read_text()))
        names = {n for n in names if not n.startswith(("java.", "javax."))} or {library.split(":")[0] + "."}
        return re.compile(r"import (static )?(" + "|".join(map(re.escape, sorted(names))) + ")")
    source = "".join((HERE.parent / "harness" / f).read_text() for f in ("adapters.py", "pilot_adapters.py"))
    body = re.search(rf"def run_{re.sub(r'[-.]', '_', library)}\(.*?(?=\ndef )", source, re.S | re.I)
    skip = {"asyncio", "inspect", "io", "os", "json", "time", "collections", "datetime", "threading", "socket", "types", "sys", "httpx", "requests"}
    names = {n for n in re.findall(r"(?m)^\s+(?:from|import) ([\w.]+)", body[0]) if n.split(".")[0] not in skip} if body else set()
    names = names or {library.replace("-", "_")}
    top = {n if n.startswith(("google.", "azure.", "opentelemetry.")) else n.split(".")[0] for n in names}
    return re.compile(r"(?m)^\s*(from|import) (" + "|".join(map(re.escape, sorted(top))) + r")\b")


def version_rule(language, library, text):
    """fixed, range, open or none: how the project asks for the library."""
    name = re.escape(library.split(":")[-1])
    if language in ("go", "java"):
        return "fixed" if re.search(rf"{name}\b", text) else "none"
    if language == "node":
        match = re.search(rf'"{name}"\s*:\s*"([^"]+)"', text)
        return "none" if not match else "fixed" if re.match(r"=?\d+\.\d+\.\d+", match[1]) and "||" not in match[1] else \
            "open" if match[1] in ("*", "latest") or match[1].startswith(">=") and "<" not in match[1] else "range"
    name = re.sub(r"[-_.]+", "[-_.]+", library)
    match = re.search(rf"(?im)(?:^|[\"'\s])({name})(?:\[[^\]]*\])?\s*(?:=\s*[\"'{{][^\n]*?)?([<>=!~^][^\"'#;\n]*)?(?=[\"'#;\n]|$)", text)
    if not match:
        return "none"
    rule = match[2] or ""
    return "fixed" if rule.startswith("==") and "*" not in rule else "range" if re.search(r"<|~|\^|\*", rule) else "open"


def read(path):
    return path.read_text(errors="replace") if path.stat().st_size < 1_000_000 else ""


def clone(repository, commit, folder):
    """The newest state of a project, or the given commit."""
    git = lambda *command: subprocess.run(["git", *command], capture_output=True, text=True, timeout=300,
                                          env={"PATH": "/usr/bin:/bin", "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"})
    url = f"https://github.com/{repository}"
    if not commit:
        return git("clone", "-q", "--depth", "1", url, str(folder))
    git("init", "-q", str(folder))
    done = git("-C", str(folder), "fetch", "-q", "--depth", "1", url, commit)
    return done if done.returncode else git("-C", str(folder), "checkout", "-q", "FETCH_HEAD")


def look(job):
    language, project = job
    folder = Path(tempfile.mkdtemp(dir="/tmp/practices"))
    record = dict(project)
    try:
        done = clone(project["repository"], project.get("commit"), folder / "p")
        if done.returncode:
            return {**record, "error": done.stderr[-100:]}
        root = folder / "p"
        record["commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        files = [p for p in root.rglob("*") if p.is_file() and not p.is_symlink() and not SKIP & set(p.relative_to(root).parts)]
        uses = used_as(language, project["library"])
        users, tests = [], []
        for path in files:
            if path.suffix in CODE[language]:
                text, name = read(path), str(path.relative_to(root))
                if TEST.search(name):
                    tests.append((name, text))
                elif uses.search(text):
                    users.append((name, text))
        names = {str(p.relative_to(root)) for p in files}
        rules = [version_rule(language, project["library"], read(p)) for p in files if any(p.match(m) for m in MANIFESTS[language])]
        bots = [b for b in BOTS if b in names]
        package = read(root / "package.json") if "package.json" in names else ""
        failing = [n for n, t in tests if FAILURE.search(t)]
        own = [Path(n).stem for n, _ in users if Path(n).stem not in ("index", "__init__", "main", "utils", "types")][:60]
        # The test imports the library itself or a file that uses it (Go and Java: a test next to such a file).
        imports = re.compile(r"(?im)^.*\b(from|import|require|mock|patch)\b.*\b(" + "|".join(map(re.escape, own)) + r")\b") if own else None
        beside = {str(Path(n).parent).replace("src/main", "src/test") for n, _ in users} if language in ("go", "java") else set()
        near = [n for n, t in tests if FAILURE.search(t) and
                (uses.search(t) or imports and imports.search(t) or str(Path(n).parent) in beside)]
        record.update(
            files_using=len(users), sets_limit=[n for n, t in users if LIMIT.search(t)][:5], sets_retries=[n for n, t in users if RETRY.search(t)][:5],
            tests=len(tests), tests_failure_any=len(failing), tests_failure_near=near[:5],
            rule=next((r for r in ("fixed", "range", "open") if r in rules), "none"),
            lock=sorted({Path(n).name for n in names} & set(LOCKS)), bots=bots + (["package.json"] if '"renovate"' in package else []),
            automerge=any("automerge" in read(root / b) for b in bots), workflows=sum(n.startswith(".github/workflows/") for n in names))
    except (subprocess.TimeoutExpired, OSError) as error:
        record["error"] = str(error)[:100]
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return record


def main():
    language, wanted = sys.argv[1], int(sys.argv[2])
    changed = {r["library"] for r in csv.DictReader(open(f"../data/{language}_confirmed.csv")) if r["counted"] == "yes"}
    projects = {}
    for project in map(json.loads, open(f"../data/projects_{language}.jsonl")):
        if project["library"] in changed and (project["stars"] or 0) >= 5:
            projects.setdefault(project["library"], []).append(project)
    order, chosen, seen = random.Random(20261227), [], set()
    for group in projects.values():
        group.sort(key=lambda p: p["repository"])
        order.shuffle(group)
    while len(chosen) < wanted and any(projects.values()):  # the libraries take turns
        for group in projects.values():
            if group and len(chosen) < wanted:
                project = group.pop()
                if project["repository"].lower() not in seen:
                    seen.add(project["repository"].lower())
                    chosen.append((language, project))
    Path("/tmp/practices").mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as pool, open(f"../data/practices_{language}.jsonl", "w") as out:
        for record in pool.map(look, chosen):
            out.write(json.dumps(record) + "\n")
            out.flush()
    print(language, len(chosen), "projects")


if __name__ == "__main__":
    main()
