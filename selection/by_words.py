"""Select client libraries by fixed rules only: popularity, release dates, and words in the name and the description.

Nobody reads anything here. The same rules hold for all four languages:
1. the package is popular (Python: rank up to 2,000; Node.js: rank up to 12,000; Java and Go: 500 dependent repositories)
2. at least ten versions, and one since 2025
3. the name or the description contains a word of CLIENT
4. neither of them contains a word of OTHER
The study itself uses a selection that also read the descriptions. This script shows what changes without reading.

Usage: python by_words.py fetch     download the names and descriptions (needs the network, about ten minutes)
       python by_words.py [PAPER]   select, compare with the libraries of the study, and count their changed updates
Input and output: ../data/packages_LANGUAGE.csv, ../data/selected_by_words.csv, PAPER/numbers_words.tex
"""
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://packages.ecosyste.ms/api/v1/registries/{}/packages"
REGISTRY = {"python": "pypi.org", "node": "npmjs.org", "java": "repo1.maven.org", "go": "proxy.golang.org"}
CLIENT = r"client|clients|sdk|api|apis|http|https|rest|fetch|request|requests|webhook|webhooks|exporter"
OTHER = (r"grpc|test|tests|testing|mock|mocks|mocking|stub|stubs|types|typings|server|servers|framework|middleware|plugin|plugins|cli|"
         r"command|parser|parse|generator|generate|codegen|proxy|agent|router|routing|schema|validation|validator|logging|logger|"
         r"react|vue|angular|browser|android|websocket|annotations|specification|polyfill|headers|starter|bom|parent")
FIELDS = ["package", "popularity", "versions", "latest", "summary"]


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "research-fetch/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            time.sleep(20 * (attempt + 1))
        except OSError:
            time.sleep(5)
    raise RuntimeError(url)


def row(package, popularity):
    text = " ".join((package["description"] or "").split())[:200]
    return [package["name"], popularity, package["versions_count"], (package["latest_release_published_at"] or "")[:10], text]


def by_dependents(language):
    """Java and Go: all packages with at least 500 dependent repositories."""
    rows = []
    for page in range(1, 200):
        found = get(API.format(REGISTRY[language]) + f"?sort=dependent_repos_count&order=desc&per_page=100&page={page}")
        rows += [row(p, p["dependent_repos_count"]) for p in found if (p["dependent_repos_count"] or 0) >= 500]
        if not found or (found[-1]["dependent_repos_count"] or 0) < 500:
            return rows


def by_rank(language):
    """Python and Node.js: the packages of the download ranking."""
    if language == "python":
        ranks = {r["package"]: int(r["rank"]) for r in csv.DictReader(open(DATA / "screening_auto.csv"))}
        urls = [API.format(REGISTRY[language]) + "/" + name for name in ranks]
    else:  # 12,000 packages: read the catalogue page by page, sorted by downloads
        ranking = csv.DictReader(open(DATA.parent / "languages/data/ranking_npm.csv"))
        ranks = {r["package"]: int(r["rank"]) for r in ranking if int(r["rank"]) <= 12000}
        urls = [API.format(REGISTRY[language]) + f"?sort=downloads&order=desc&per_page=100&page={page}" for page in range(1, 201)]
    with ThreadPoolExecutor(4) as pool:
        found = [p for answer in pool.map(get, urls) if answer for p in (answer if isinstance(answer, list) else [answer])]
    return sorted((row(p, ranks[p["name"]]) for p in {p["name"]: p for p in found}.values() if p["name"] in ranks), key=lambda r: r[1])


def has(words, text):
    return re.search(rf"(?<![a-z])({words})(?![a-z])", re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower())


def fetch():
    for language in REGISTRY:
        path = DATA / f"packages_{language}.csv"
        if not path.exists():
            rows = by_rank(language) if language in ("python", "node") else by_dependents(language)
            with open(path, "w", newline="") as out:
                csv.writer(out).writerows([FIELDS, *rows])
            print(language, len(rows), "packages", flush=True)


def decide(package):
    text = package["package"] + " " + package["summary"]
    if int(package["versions"] or 0) < 10 or package["latest"] < "2025":
        return "too few or old releases"
    if not has(CLIENT, text):
        return "no word of a client"
    other = has(OTHER, text)
    return f"other kind: {other[1]}" if other else "selected"


def main():
    study = {(r["language"], r["library"]): (int(r["changed"]), int(r["updates"])) for r in csv.DictReader(open(DATA / "publishers.csv"))}
    rows = []
    for language in REGISTRY:
        for package in csv.DictReader(open(DATA / f"packages_{language}.csv")):
            in_study = (language, package["package"]) in study
            decision = decide(package)
            if in_study or decision == "selected":
                rows.append([language, package["package"], decision, "yes" if in_study else "no", package["summary"]])
    with open(DATA / "selected_by_words.csv", "w", newline="") as out:
        csv.writer(out).writerows([["language", "package", "decision", "in_study", "summary"], *rows])
    print("language: selected by words, of these in the study, libraries of the study")
    both = {(r[0], r[1]) for r in rows if r[2] == "selected" and r[3] == "yes"}
    for language in REGISTRY:
        print(f"{language}: {sum(r[0] == language and r[2] == 'selected' for r in rows)}, "
              f"{sum(l == language for l, _ in both)}, {sum(l == language for l, _ in study)}")
    numbers = {}
    for key, name, part in (("All", "all libraries of the study", study), ("Both", "also selected by words", both), ("Other", "not selected by words", set(study) - both)):
        changed, updates = (sum(study[library][i] for library in part) for i in (0, 1))
        print(f"{name}: {len(part)} libraries, {changed} of {updates} updates changed, {100 * changed / updates:.1f}%")
        numbers |= {f"nWords{key}": len(part), f"nWords{key}Pct": f"{100 * changed / updates:.1f}"}
    if len(sys.argv) > 1:
        lines = [f"\\newcommand{{\\{name}}}{{{value}}}\n" for name, value in numbers.items()]
        (Path(sys.argv[1]) / "numbers_words.tex").write_text("% Written by selection/by_words.py\n" + "".join(lines))


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else main()
