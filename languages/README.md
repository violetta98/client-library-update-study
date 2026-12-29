# languages

The same measurement for Node.js, Java, and Go. The folders `node/`, `java/`, and `go/` hold one short program per library.

| Script | What it does |
|---|---|
| `check_adapters.py` | Build the oldest, middle and newest version of some libraries and make one successful call each. |
| `downloads_npm.py` | Monthly downloads of the selected Node.js libraries. Output: node/downloads.csv (one slow request per package). |
| `main_run.py` | Run the main experiment for Node.js, Java or Go: build a small batch, measure it offline, delete it. |
| `measure.py` | Measure built versions of Node.js, Java or Go libraries. Server, faults and output are those of ../harness. |
| `prepare.py` | Choose the versions of the Node.js, Java and Go libraries and build a small program for each. |
| `rank.py` | Download the most used packages of npm, Maven Central and Go. |
| `select_node.py` | Apply the selection rules to the Node.js libraries: rank up to 12,000 in the download ranking, at least 10 final releases since 2020, and one since 2025. Pilot libraries stay in and are marked. |
