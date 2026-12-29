"""When the answer to a write is lost, is the write sent again? And could the service recognise the copy?

Uses the case "one reset": the server reads the whole request, drops the connection, and answers the next one.
A service that had already done the work would do it twice, unless the request carries a key that shows the copy.
The keys are read from a normal write of the same version, because runs with a fault do not keep the request.
Usage: python duplicates.py LANGUAGE FOLDER     Output: ../data/duplicates_LANGUAGE.csv
"""
import collections
import csv
import json
import re
import sys
from urllib.parse import unquote

from explicit import load

KEY = re.compile(r"idempoten|x-amz-sdk-invocation|client[-_]?token|dedup|message[-_]?id|transaction[-_]?id|insert[-_]?id|event[-_]?id|\buuid\b", re.I)


def keys(run):
    """Names of headers and JSON fields in a normal write that a service could use to recognise a copy."""
    names = set()
    for request in run["requests"]:
        names |= {k.lower() for k, _ in request["headers"] if KEY.search(k)}
        names |= {"body:" + k for k, _ in re.findall(r'"([$\w-]+)"\s*:\s*"([^"]{8,})"', unquote(str(request.get("body") or ""))) if KEY.search(k)}
    return sorted(names)


def main():
    language, folder = sys.argv[1:]
    cells = load(f"{folder}/repeat*_{language}/*.runs.jsonl")
    for key, runs in load(f"{folder}/bisect*_{language}/*.runs.jsonl").items():
        cells[key] += runs
    normal = collections.defaultdict(list)
    for part in (f"data/repeat*_{language}", f"data/bisect*_{language}", "data/batches", "data/pilot_batches", f"languages/data/batches_{language}"):
        for key, runs in load(f"{folder}/../{part}/*.runs.jsonl").items():
            if key[2:] == ("write", "ok"):
                normal[key[:2]] += [r for r in runs if r.get("requests")]
    rows, count = [], collections.Counter()
    seen = set()
    for row in csv.DictReader(open(f"../data/{language}_confirmed.csv")):
        update = row["library"], row["old"], row["new"]
        if row["counted"] != "yes" or row["operation"] != "write" or not row["what"].startswith("once_reset") or update in seen:
            continue
        seen.add(update)
        old, new = (cells[row["library"], row[side], "write", "once_reset"] for side in ("old", "new"))
        sent = [min(r["attempts"] for r in runs) for runs in (old, new)]
        way = "repeats now" if sent[0] < 2 <= sent[1] else "no longer repeats" if sent[1] < 2 <= sent[0] else "other"
        version = row["new" if way == "repeats now" else "old"]
        run = next(iter(normal[row["library"], version]), None)
        key = keys(run) if run else []
        method = next((r["method"] for r in reversed(run["requests"]) if r["method"] != "GET"), "GET") if run else ""
        if not run:
            print("no normal run:", *update)
        count[way, "with a key" if key else "without a key"] += 1
        rows.append([*update, row["level"], way, method, *sent, " ".join(key)])
    with open(f"../data/duplicates_{language}.csv", "w", newline="") as out:
        csv.writer(out).writerows([["library", "old", "new", "level", "change", "method", "sent_old", "sent_new", "same_key"], *rows])
    print(language, dict(count))


if __name__ == "__main__":
    main()
