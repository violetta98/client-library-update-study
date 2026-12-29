"""Monthly downloads of the selected Node.js libraries. Output: node/downloads.csv (one slow request per package)."""
import csv
import json
import time

from prepare import get

known = {r["package"] for r in csv.DictReader(open("node/downloads.csv"))}
with open("node/downloads.csv", "a", newline="") as out:
    writer = csv.writer(out)
    for name in json.load(open("node/libraries.json")):
        if name in known:
            continue
        data = json.loads(get("https://api.npmjs.org/downloads/point/last-month/" + name) or "{}")
        writer.writerow([name, data.get("downloads", "")])
        out.flush()
        time.sleep(6)
