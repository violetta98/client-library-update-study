"""Compare the saved runs of the Go projects by the rules of analysis/compare.py.

Usage: python3 go_compare.py FOLDER     FOLDER has PROJECT.old.json and PROJECT.new.json from run_case_full.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "analysis"))
from compare import failure_change, request_changes  # noqa: E402

FAULTS = ("503", "429_ra", "reset", "stall", "once_reset")
VERSIONS = {"hetznercloud_cli": ("v2.21.1", "v2.22.0"), "mosaxiv_clawlet": ("v1.26.0", "v1.27.0"), "novaura_storyden": ("v1.19.1", "v1.20.0"),
            "blackrock_axis": ("v0.6.6", "v0.7.0"), "thomaspoignant_go-feature-flag": ("v1.26.0", "v1.27.0"), "k8sgpt-ai_k8sgpt": ("v1.19.3", "v1.19.4"),
            "strelov1_freehire": ("v1.52.11", "v1.53.0"), "kyverno_kyverno": ("v0.12.1", "v0.13.0")}


def runs(path, version, fault, measured_only):
    found = [dict(r, version=version, block_s=r["seconds"]) for r in json.loads(path.read_text()) if r["fault"] == fault]
    if measured_only:
        found = [dict(r, requests=[q for q in r["requests"] if q["operation"]]) for r in found]
    return found


for old_file in sorted(Path(sys.argv[1]).glob("*.old.json")):
    project = old_file.name[:-len(".old.json")]
    new_file = old_file.with_name(project + ".new.json")
    old_version, new_version = VERSIONS[project]
    print("==", project)
    for measured_only in (True, False):
        old, new = (runs(f, v, "ok", measured_only) for f, v in ((old_file, old_version), (new_file, new_version)))
        for name, before, after in request_changes(old, new):
            print("  request" if measured_only else "  all requests", name, "|", before[:150], "->", after[:150])
    for fault in FAULTS:
        old, new = runs(old_file, old_version, fault, True), runs(new_file, new_version, fault, True)
        kinds = {failure_change(a, b) for a in old for b in new}
        for side, rs in (("old", old), ("new", new)):
            print(f"  {fault:10} {side} attempts", [r["attempts"] for r in rs], "seconds", [r["seconds"] for r in rs], "failed", [bool(r["error"]) for r in rs],
                  "first gaps", rs[0]["gaps"][:4], "cut off" if any(r["censored"] for r in rs) else "")
        print("  ->", " / ".join(sorted(k or "same" for k in kinds)))
