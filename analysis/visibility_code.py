"""Code by fixed rules whether the notes of a release tell about its change. Nobody judges anything here.

found: one line names the behaviour and the right direction; mentioned: a line names the behaviour only;
not found: notes exist but have no such line; no notes: nothing was published for this release.
The same rules are applied to the control release (the one before), which did not have the change.
Usage: python visibility_code.py LANGUAGE     Input: visibility_LANGUAGE.csv, notes_LANGUAGE.jsonl
Output: ../data/visibility_rules_LANGUAGE.csv
"""
import collections
import csv
import json
import re
import sys

TOPIC = {"attempts": re.compile(r"\bretr(y|ies|ied|ying|yable)|attempts?\b|back[- ]?off|reconnect", re.I),
         "waiting limit": re.compile(r"time[-_ ]?outs?|deadline|\bhang(s|ing)?\b", re.I)}
TOPIC["outcome"] = TOPIC["attempts"]
UP = re.compile(r"\badd|\bintroduc|\bimplement|\bsupport|\benabl|\bincreas|\brais(e|ed|ing)\b|automatic|\bnow\b|\bnew\b|by default|\blonger\b|\bmore\b|\bfix", re.I)
DOWN = re.compile(r"\bremov|\bdisabl|\bdrop|\breduc|\bdecreas|\bno longer\b|\bstop|\bdo(es)? not\b|\bdon'?t\b|\bavoid|\bprevent|\blower|\bshort|\bfewer\b|\bnever\b|\bfix", re.I)
COMMON = {"body", "meaning", "query", "header", "path", "method", "none", "null", "true", "false", "accept", "type", "content", "number", "requests",
          "request", "name", "value", "data", "input", "json", "application", "text", "post", "get", "put", "http", "https", "api", "version", "bytes", "missing"}


def request_names(change):
    """Words of the changed parts: names of headers, fields and parts of the path."""
    names = set()
    for part in change.split(" | "):
        what, _, values = part.partition(": ")
        names |= set(re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", what))
        if what.startswith(("path", "header")):
            before, _, after = values.partition(" => ")
            first, second = (set(re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", side)) for side in (before, after))
            names |= first ^ second
    return {n for n in names if n.lower() not in COMMON}


def lines(record):
    """Notes for readers (release text and change log) and commit titles, which few users read."""
    split = lambda text: [line.strip() for line in re.split(r"\n+", text or "") if line.strip()]
    return split(record.get("release_text")) + split(record.get("change_log")), record.get("commits") or []


def judge(unit, texts):
    if unit["kind"] == "request":
        names = request_names(unit["change"])
        forms = {re.sub(r"[-_ ]", "", n).lower() for n in names}
        hits = [t for t in texts if any(f in re.sub(r"[-_ ]", "", t).lower() for f in forms)]
        return ("found" if hits else "not found"), hits[:3]
    hits = [t for t in texts if TOPIC[unit["kind"]].search(t)]
    if not hits:
        return "not found", []
    first = unit["change"].split(":")[0]
    up = first in ("more", "longer", "removed")  # a removed limit means waiting longer
    if first == "added":
        right = [t for t in hits if UP.search(t)]
    elif first == "removed":
        right = [t for t in hits if DOWN.search(t)]
    else:
        right = [t for t in hits if (UP if up else DOWN).search(t)]
    return ("found", right[:3]) if right else ("mentioned", hits[:3])


def main():
    language = sys.argv[1]
    notes = {(r["library"], r["new"], r["kind"]): r for r in map(json.loads, open(f"../data/notes_{language}.jsonl"))}
    rows, count = [], collections.Counter()
    for unit in csv.DictReader(open(f"../data/visibility_{language}.csv")):
        row = [unit["id"], unit["library"], unit["old"], unit["new"], unit["kind"], unit["change"]]
        for which in ("change", "control"):
            record = notes.get((unit["library"], unit["new"], which))
            readers, commits = lines(record) if record else ([], [])
            code, hits = judge(unit, readers) if readers else ("no notes", [])
            commit_code, commit_hits = judge(unit, commits) if commits else ("no notes", [])
            row += [code, " || ".join(h[:250] for h in hits), commit_code, " || ".join(h[:150] for h in commit_hits)]
            count[which, "attempts/limit" if unit["kind"] != "request" else "request", code] += 1
        rows.append(row)
    with open(f"../data/visibility_rules_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["id", "library", "old", "new", "kind", "change", "notes", "notes_lines", "commits", "commits_lines",
                                    "control_notes", "control_lines", "control_commits", "control_commits_lines"], *rows])
    for key, value in sorted(count.items()):
        print(language, *key, value)


if __name__ == "__main__":
    main()
