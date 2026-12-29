"""Would a comparison of public interfaces have warned? griffe for Python, japicmp for Java, apidiff for Go.

Usage (in a container with network, no measurements): python3 interfaces.py python|java|go SAMPLE.csv VERSIONS.jsonl OUT.jsonl
Each package is downloaded without its dependencies, only the library itself is compared. See protocol/BUILD_TEST.md, part D.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

LANGUAGE, SAMPLE, VERSIONS, OUT = sys.argv[1:]
SUBJECT = re.compile(r"time_?out|retr(y|ies)|attempt|back_?off|header", re.I)
MODULES = {(v["library"], v["version"]): v.get("module") for v in map(json.loads, open(VERSIONS))}


def run(*command, cwd=None, limit=900):
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=limit, env={**os.environ, "GOWORK": "off"})
    if done.returncode:
        raise RuntimeError((done.stderr or done.stdout)[-600:])
    return done.stdout


def python(library, versions, folder):
    import griffe
    sides = []
    for side, version in zip("ab", versions):
        run(sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--no-compile", "--ignore-requires-python", "--target", f"{folder}/{side}", f"{library}=={version}")
        names = sorted(p.name.removesuffix(".py") for p in Path(folder, side).iterdir()
                       if (p.is_dir() and any(p.rglob("*.py")) or p.suffix == ".py") and re.fullmatch(r"[A-Za-z]\w*(\.py)?", p.name) and p.name not in ("tests", "test", "bin"))
        sides.append({name: griffe.load(name, search_paths=[f"{folder}/{side}"], allow_inspection=False, resolve_aliases=False) for name in names})
    lines = []
    for name in sides[0]:
        if name not in sides[1]:
            lines.append(f"package {name} was removed")
            continue
        lines += [b.explain(griffe.ExplanationStyle.ONE_LINE) for b in griffe.find_breaking_changes(sides[0][name], sides[1][name])]
    return lines


def java(library, versions, folder):
    group, name = library.split(":")
    for side, version in zip("ab", versions):
        address = f"https://repo1.maven.org/maven2/{group.replace('.', '/')}/{name}/{version}/{name}-{version}.jar"
        with urlopen(Request(address, headers={"User-Agent": "research-fetch/1.0"}), timeout=120) as answer:
            Path(folder, f"{side}.jar").write_bytes(answer.read())
    text = run("java", "-jar", "/tools/japicmp.jar", "-o", f"{folder}/a.jar", "-n", f"{folder}/b.jar", "--only-incompatible", "--ignore-missing-classes")
    return [line.strip() for line in text.splitlines() if re.match(r"\s*(\*\*\*|---|\+\+\+)!", line)]


def go(library, versions, folder):
    for side, version in zip("ab", versions):
        module = MODULES[library, version] or library
        found = json.loads(run("go", "mod", "download", "-json", f"{module}@{version}", cwd=folder))
        shutil.copytree(found["Dir"], f"{folder}/{side}")
        run("chmod", "-R", "u+w", f"{folder}/{side}")
        if not Path(folder, side, "go.mod").exists():
            shutil.copy(found["GoMod"], f"{folder}/{side}/go.mod")
        for extra in ("vendor", "example", "examples", "_examples", "internal/s3testing"):  # not part of the interface, some do not compile
            shutil.rmtree(f"{folder}/{side}/{extra}", ignore_errors=True)
        settings = json.loads(run("go", "mod", "edit", "-json", cwd=f"{folder}/{side}"))
        for r in settings.get("Replace") or []:  # paths inside the repository of the library
            if "Version" not in r["New"]:
                old = r["Old"]["Path"] + (f"@{r['Old']['Version']}" if r["Old"].get("Version") else "")
                run("go", "mod", "edit", f"-dropreplace={old}", cwd=f"{folder}/{side}")
        run("apidiff", "-m", "-w", f"{folder}/{side}.export", module, cwd=f"{folder}/{side}")
    text = run("apidiff", "-m", "-incompatible", f"{folder}/a.export", f"{folder}/b.export", cwd=folder)
    return [line.strip("- ") for line in text.splitlines() if line.startswith("- ")]


def compare(update):
    with tempfile.TemporaryDirectory() as folder:
        try:
            lines = globals()[LANGUAGE](update["library"], (update["old"], update["new"]), folder)
            result = {"reported": len(lines), "subject": sum(bool(SUBJECT.search(x)) for x in lines), "lines": [x[:300] for x in lines if SUBJECT.search(x)][:20] or [x[:300] for x in lines[:5]]}
        except Exception as problem:  # noqa: BLE001 - every failure is reported in the output
            result = {"problem": f"{type(problem).__name__}: {problem}"[-600:]}
        finally:
            subprocess.run(["chmod", "-R", "u+w", folder], capture_output=True)
    print(update["library"], update["old"], update["new"], {k: v for k, v in result.items() if k != "lines"}, flush=True)
    return {**update, **result}


updates = [u for u in csv.DictReader(open(SAMPLE)) if u["language"] == LANGUAGE]
with ThreadPoolExecutor(2) as pool, open(OUT, "w") as out:
    out.writelines(json.dumps(r) + "\n" for r in pool.map(compare, updates))
