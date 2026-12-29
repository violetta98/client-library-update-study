"""Get the projects and install each one twice: with the old and with the new version of the library, everything else equal.

Runs in the container with a network. Usage: python build.py [PAIR ...]     Output: /srv/NAME/{src,old,new}
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from pairs import PAIRS, UPDATES


def run(*command):
    done = subprocess.run(command, capture_output=True, text=True, env={**os.environ, "UV_LINK_MODE": "copy"})
    if done.returncode:
        raise RuntimeError(done.stderr[-600:])
    return done.stdout


def plain(requirement):
    return re.split("[=<@ ]", requirement)[0].lower().replace("_", "-")


def build(name):
    update, repository, tag, packages, _, _ = PAIRS[name]
    old, new = UPDATES[update]
    home = Path("/srv") / name
    shutil.rmtree(home, ignore_errors=True)
    run("git", "clone", "-q", "--depth", "1", "--branch", tag, f"https://github.com/{repository}", str(home / "src"))
    for side in ("old", "new"):
        run("uv", "venv", "-q", "--python", "3.12", str(home / side))
    source = [x for p in ("pycurl", "pyro4", "serpent", "pylibmc") for x in ("--no-binary", p)]
    run("uv", "pip", "install", "-q", "--only-binary", ":all:", *source, "--python", str(home / "old"), *packages.split(), *old)
    frozen = run("uv", "pip", "freeze", "--python", str(home / "old")).splitlines()
    target = {plain(p) for p in new}
    run("uv", "pip", "install", "-q", "--no-deps", "--python", str(home / "new"), *[p for p in frozen if plain(p) not in target], *new)
    return len(frozen)


if __name__ == "__main__":
    for name in sys.argv[1:] or PAIRS:
        try:
            print(name, "built,", build(name), "packages", flush=True)
        except RuntimeError as error:
            print(name, "FAILED", error, flush=True)
