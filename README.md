# What Green Builds Miss: how dependency updates change client–service communication

Code and data of the paper *What Green Builds Miss: An Empirical Study of How Dependency Updates Change
Client–Service Communication*. All recordings and the plan of the study are on Zenodo:
[10.5281/zenodo.25771174](https://doi.org/10.5281/zenodo.25771174).

A program calls a client library, and the library talks to a service. An update of the library can change what the
service receives, how often it receives it, and how long the program waits, while all tests stay green. We measured
8,609 updates of 338 client libraries for Python, Node.js, Java, and Go against a local server that records requests
and breaks them on purpose.

![One lost reply before and after an update of redis-py](figures/lost_reply.png)

## Check your own update

`tool/contract.py` runs your program before and after an update and prints what changed. It needs only Python.

    python contract.py record contract.json -- python my_call.py
    # update the library
    python contract.py check contract.json -- python my_call.py

[tool/README.md](tool/README.md) has an example and a build step for every pull request.

## Interesting tables

| File | Content |
|---|---|
| `data/reported_problems.csv` | problems that users reported in public, next to the change that we measured |
| `data/{python,node,java,go}_exact.csv` | every change with the exact release |
| `data/own_code.csv` | what the update changes for the projects' own calls |
| `data/explicit.csv` | what a time limit and a number of retries in the code change |
| `data/noticed_causes.csv` | the projects whose tests failed, and why |

## Compute the results again

You need Python 3.10 or newer and `raw.zip` from [Zenodo](https://doi.org/10.5281/zenodo.25771174).

    unzip raw.zip -d raw
    bash reproduce.sh raw out

This computes every table, number, and figure of the paper from the recordings in about ten minutes and compares them
with the files in `paper/`. The steps are listed, one line each, in `analysis/all.sh`.

Tests: `pip install pytest urllib3`, then `pytest` in `analysis/` and `pytest test_server.py` in `harness/`.

## What a script decides and what was read

Scripts make every measurement, comparison, and count, and they give the same result each time. Some steps need reading.
The main ones are whether a library mainly calls a service, whether release notes name a change, why a project's tests
failed, and which call of a project to run. These decisions are stored in tables, so the scripts can run without
repeating them. For the first two there is also a script that uses fixed words only (`selection/by_words.py` and
`analysis/visibility_code.py`). How the reading was done and checked is described on Zenodo.

## Measure again

You need Docker and, to install the versions, the internet. The measurements themselves run in containers that have no
access to the internet: a client can reach only the local server.

    docker build -t client-update-study .                  # Python
    docker build -t client-update-languages languages      # Node.js, Java, Go
    python3 main_run.py 4                                  # Python; the number is how many run at once
    python3 languages/main_run.py node 4                   # or java, go

The whole study took about two days on four Amazon EC2 machines (m7i.2xlarge: 8 virtual CPUs, 32 GB of memory).

## Folders

| Folder | Content |
|---|---|
| `tool/` | the check for your own project |
| `harness/` | the server, the runner, and the Python calls: one read and one write per library |
| `languages/` | the same for Node.js, Java, and Go |
| `selection/` | how the libraries were chosen |
| `projects/` | dependent projects: search, tests, their own calls, the build test |
| `real/` | runs against real servers |
| `analysis/` | from recordings to tables |
| `figures/` | from tables to figures |
| `figures/article/` | the figures and additional numbers of the journal article: `python figures.py`, `python extra_numbers.py` |
| `data/` | the result tables, explained in [data/README.md](data/README.md) |
| `paper/` | `numbers.tex`: the numbers and tables as they stand in the paper |

The plan of the study, its later changes, and the rules for reading are on Zenodo.
