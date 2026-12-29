"""The project's own tests, once: go_tests.py JOB.json FOLDER_IN_WORK OUT.json (uses project.py)."""
import json
import sys

sys.path.insert(0, "/code")
import project  # noqa: E402

job_file, side, out = sys.argv[1:]
results, code, log = project.test_go(json.load(open(job_file)), side, [])
json.dump({"side": side, "code": code, "results": results, "log": log[-8000:]}, open(out, "w"), indent=1)
print(side, "exit", code, {s: list(results.values()).count(s) for s in ("passed", "failed", "skipped")})
