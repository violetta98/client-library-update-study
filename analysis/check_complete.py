"""Check that every finished batch contains every planned run.

Usage: python check_complete.py python|node|java|go [folder with the results, default ..]
"""
import collections
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))
from run import ALL_OPERATIONS, REDIS_FAULTS, chosen_for_control
from transitions import FOLDERS

FAULTS = ("ok", "503", "429_ra", "reset", "stall", "once_reset")


def planned(language, library, settings):
    """Yield (operation, fault) for every cell that must exist."""
    if language == "python":
        methods = dict(zip(("read", "write"), ALL_OPERATIONS[library][::2]))
        redis = library == "redis"
    else:
        methods = {name: settings[library].get(name) for name in ("read", "write")}
        redis = settings[library].get("redis")
    for operation, method in methods.items():
        for fault in FAULTS if method else ():
            if not redis or fault in REDIS_FAULTS:
                yield operation, fault


def main():
    language, root = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".."
    settings = {} if language == "python" else json.loads((ROOT / "languages" / language / "libraries.json").read_text())
    runs = missing = failed = no_result = 0
    failures = collections.Counter()
    folders = FOLDERS[language] + [f"data/fix*_{language}"]
    for path in sorted(p for folder in folders for p in glob.glob(f"{root}/{folder}/*.done")):
        base = path[: -len(".done")]
        try:
            done = [json.loads(line) for line in open(base + ".runs.jsonl")]
        except FileNotFoundError:
            done = []
        keys = [(r["library"], r["version"], r["operation"], r["fault"], r["rep"]) for r in done]
        assert len(keys) == len(set(keys)), f"duplicate runs in {base}"
        runs += len(keys)
        no_result += sum(bool(r["attempts"]) and r["block_s"] is None and not r["censored"] for r in done)
        for v in map(json.loads, open(base + ".versions.jsonl")):
            if not v.get("python") and not v.get("variant"):
                failed += 1
                failures[v["library"]] += 1
                continue
            for operation, fault in planned(language, v["library"], settings):
                cell = (v["library"], v["version"], operation, fault)
                for rep in range(2 if fault == "ok" or chosen_for_control(*cell) else 1):
                    if (*cell, rep) not in keys:
                        missing += 1
                        print("missing", *cell, rep)
    print(f"{runs} runs, {missing} missing, {no_result} ended without a result, "
          f"{failed} versions could not be installed {dict(failures.most_common(8))}")


if __name__ == "__main__":
    main()
