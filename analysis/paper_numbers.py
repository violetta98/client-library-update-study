"""Write every number of RQ1 (checks), RQ3 and RQ4 that the paper mentions as a LaTeX command.

Usage: python paper_numbers.py DRAFT     Input: the CSV files in ../data. Output: DRAFT/numbers_rest.tex
"""
import collections
import csv
import json
import resample
import visibility_final
import os
import glob
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from practices_summary import projects_read
from summary import wilson
from transitions import excluded

LANGUAGES = ("python", "node", "java", "go")
NUMBERS = {}


def rows(pattern):
    return [r for path in sorted(glob.glob(f"../data/{pattern}")) for r in csv.DictReader(open(path))]


def each(name):
    return [r for language in LANGUAGES for r in rows(f"{language}_{name}.csv" if name in ("exact", "confirmed") else f"{name}_{language}.csv")]


def put(name, value):
    NUMBERS[name] = f"{value:,}" if isinstance(value, int) else str(value)


def share(name, k, n):
    low, high = wilson(k, n)
    put(name, k)
    put(name + "Of", n)
    put(name + "Pct", f"{100 * k / n:.0f}")
    put(name + "CI", f"{100 * low:.0f}--{100 * high:.0f}")


def level(old, new):
    a, b = ([int(x) for x in re.findall(r"\d+", v)[:2]] for v in (old, new))
    return "patch" if a == b else "other"


def checks():
    exact = collections.defaultdict(set)  # release: last versions with the old behaviour
    for language in LANGUAGES:
        for r in rows(f"{language}_exact.csv"):
            if r["still_open"] == "0":
                exact[language, r["library"], r["first_new"]].add(r["last_old"])
    patches = [release for release, before in exact.items() if any(level(old, release[2]) == "patch" for old in before)]
    share("nExactPatch", len(patches), len(exact))
    put("nExactPatchZero", sum(re.match(r"v?0\.", new) is not None for _, _, new in patches))
    versions = rows("version_counts.csv")
    put("nVersionsTried", sum(int(r["tried"]) for r in versions))
    put("nVersionsFailed", sum(int(r["tried"]) - int(r["measured"]) for r in versions))
    put("nNotFoundExact", sum(r["still_open"] != "0" for r in each("exact")))
    put("nNotConfirmed", sum(r["status"] == "not confirmed" for r in each("confirmed")))
    control = [r for language in LANGUAGES for r in rows(f"{language}_control.csv")]
    share("nControl", sum(bool(r["difference"]) for r in control), len(control))
    origins = Counter(r["origin"] for language in ("python", "node") for r in rows(f"origin_{language}.csv"))
    share("nOriginOther", origins["other package"], origins["library"] + origins["other package"])
    put("nOriginOpen", origins["unclear"] + origins["not measured"])
    real = Counter(r["status"] for r in each("real"))
    share("nReal", real["same"], real["same"] + real["different"])
    put("nRealDifferent", real["different"])
    updates = {}
    for language in LANGUAGES:
        for r in rows(f"runtime_{language}.csv"):
            updates.setdefault((language, r["library"], r["old"], r["new"]), set()).add(r["status"])
    measured = [s for s in updates.values() if s & {"same change", "no change"}]
    if measured:
        put("nRuntimeNot", len(updates) - len(measured))
        share("nRuntime", sum("same change" in s for s in measured), len(measured))


def projects():
    pairs = rows("pairs.csv")
    good = [r for r in pairs if r["status"] == "tested"]
    # Some projects were tested with two or three updates; a project counts once, with the best result of its updates.
    units = defaultdict(list)
    for r in good:
        units[r["now"]].append(r)
    using = [u for u in units.values() if any(int(r["uses library"] or 0) for r in u)]
    put("nProjects", len(units))
    put("nPairs", len(good))
    put("nPairsFailed", sum(r["status"] in ("tests do not start", "fewer than ten tests pass", "time limit or unstable") for r in pairs))
    put("nPairsUncounted", sum(r["status"] == "change not counted" for r in pairs))
    put("nProjectsRepeated", sum(len(u) > 1 for u in units.values()))
    put("nProjectLibraries", len({(r["language"], r["library"]) for r in good}))
    put("nProjectTests", sum(int(r["stable"]) for r in good))
    put("nProjectMedian", sorted(max(int(r["stable"]) for r in u) for u in units.values())[len(units) // 2])
    for language, name in zip(LANGUAGES, ("Python", "Node", "Java", "Go")):
        put("nProjects" + name, sum(u[0]["language"] == language for u in units.values()))
    share("nNoticed", sum(any(int(r["noticed"]) for r in u) for u in units.values()), len(units))
    causes = Counter(r["cause"] for r in rows("noticed_causes.csv"))
    share("nHeard", causes["communication"] + causes["side effect"], len(units))
    put("nHeardInterface", causes["interface"])
    hand = rows("author_check_failing.csv")
    share("nCauseSame", sum(r["author"] == r["reading before the check"] for r in hand), len(hand))
    wide = [r for r in pairs if r["status"] in ("tested", "other major version")]
    share("nNoticedWide", sum(int(r["noticed"]) > 0 for r in wide), len(wide))
    share("nUsing", len(using), len(units))
    put("nUsingGo", sum(u[0]["language"] == "go" for u in using))
    request = [u for u in using if any("request" in r["change"] and int(r["uses library"] or 0) for r in u)]
    reacted = {r["project"] for r in rows("noticed_causes.csv") if r["cause"] != "interface"}
    share("nUsingRequest", sum(any(r["repository"] in reacted for r in u) for u in request), len(request))
    offline = [u for u in using if any(r["uses library and connects"] != "" for r in u)]  # Gradle itself needs connections, so this control is missing there
    share("nConnecting", sum(any(int(r["uses library and connects"] or 0) for r in u) for u in offline), len(offline))


def own_code():
    """The projects' own code against the test server, before and after the update (own_code.py)."""
    own = [r for r in rows("own_code.csv") if r["outcome"] != "left out"]
    kinds = Counter(r["outcome"] for r in own)
    changed = [r for r in own if r["outcome"] == "changed"]
    put("nOwnAll", len(own))
    put("nOwnUnreached", kinds["not reachable"])
    put("nOwnBroken", kinds["could not be run"])
    share("nOwnChanged", len(changed), len(changed) + kinds["same"])
    put("nOwnRequest", sum(r["part"] == "request" for r in changed))
    put("nOwnFailure", sum(r["part"] in ("failure", "both") for r in changed))
    share("nOwnNoticed", sum(int(r["noticed"]) > 0 for r in changed), len(changed))
    share("nOwnDrawn", len(changed), len(own))
    tested = {(r["repository"].lower(), r["library"], r["new"]): int(r["uses library"] or 0) for r in rows("pairs.csv")}
    put("nOwnTested", sum(tested[r["repository"].lower(), r["library"], r["new"]] > 0 for r in changed))


def undone():
    """Changes of attempts or waiting time that the same library takes back later."""
    later = rows("undone.csv")
    counted = [(language, r["library"], r["old"], r["new"]) for language in LANGUAGES
               for r in rows(f"{language}_confirmed.csv") if r["counted"] == "yes" and r["kind"] == "failure"]
    share("nUndone", len(later), len(set(counted)))
    put("nUndoneLibraries", len({(r["language"], r["library"]) for r in later}))
    put("nUndoneDays", int(statistics.median(int(r["days"]) for r in later)))


def exposure():
    """Public repositories that depend on the libraries whose updates start to repeat a write (exposure.py)."""
    dependents = sorted(int(r["dependent repositories"] or 0) for r in rows("exposure.csv"))
    put("nExposedLibraries", len(dependents))
    put("nExposedMany", sum(n >= 10_000 for n in dependents))
    put("nExposedMost", f"{dependents[-1] // 1000 * 1000:,}")


def blind_test():
    """The simple check on updates that were installed and measured again (check_test.py)."""
    tested = [r for r in rows("check_test.csv") if r["measured"] == "1"]
    counted, others = [r for r in tested if r["counted"] == "1"], [r for r in tested if r["counted"] == "0"]
    share("nBlind", sum(r["known change found"] == "1" for r in counted), len(counted))
    share("nBlindAlarm", sum(bool(r["alarms"]) for r in others), len(others))
    # What 100 ordinary updates would bring: the share of changed updates comes from RQ1.
    changed = len(rows("reveal.csv")) / sum(n for _, n in resample.changed_updates().values())
    put("nHundredChanged", round(100 * changed * sum(bool(r["alarms"]) for r in counted) / len(counted)))
    put("nHundredOther", round(100 * (1 - changed) * sum(bool(r["alarms"]) for r in others) / len(others)))


def other_packages():
    """The main share without the updates in which another package alone caused every counted change (Python and Node.js)."""
    alone = 0
    for language in ("python", "node"):
        origin = {(r["library"], r["first_new"], r["operation"], r["fault"]): r["origin"] for r in rows(f"origin_{language}.csv")}
        exact = {(r["library"], r["old"], r["new"], r["operation"], r["fault"]): r["first_new"] for r in rows(f"{language}_exact.csv")}
        causes = defaultdict(set)
        for r in rows(f"{language}_confirmed.csv"):
            if r["counted"] == "yes":
                fault = r["what"].split(":")[0]
                first = exact.get((r["library"], r["old"], r["new"], r["operation"], fault))
                cause = origin.get((r["library"], first, r["operation"], fault)) if r["kind"] == "failure" else "request"
                causes[r["library"], r["old"], r["new"]].add(cause)
        alone += sum(c == {"other package"} for c in causes.values())
    changed, updates = (sum(x) for x in zip(*resample.changed_updates().values()))
    put("nOtherAlone", alone)
    put("nRuleNoOtherPct", f"{100 * (changed - alone) / updates:.1f}")


def selection():
    checked = rows("author_check_libraries.csv")
    share("nPick", sum(r["selected"] == r["author"] for r in checked), len(checked))
    service = [r for r in checked if r["result"] != "general client"]
    share("nPickService", sum(r["selected"] == r["author"] for r in service), len(service))
    calls, changes = rows("author_check_calls.csv"), rows("author_check_described.csv")
    share("nCallTypical", sum(r["typical call"] == "yes" for r in calls), len(calls))
    share("nChangeRight", sum(r["change of the communication"] == "yes" for r in changes), len(changes))


def reports():
    checked = rows("author_check_reports.csv")
    share("nReportYes", sum(r["author"] == "yes" for r in checked), len(checked))


def described():
    result = rows("described_result.csv")
    ran = [r for r in result if r["result"] != "could not be run"]
    ours = [r for r in ran if r["result"] != "other call or condition"]
    put("nDescribed", len(result))
    put("nDescribedElsewhere", len(ran) - len(ours))
    put("nDescribedFailed", len(result) - len(ran))
    share("nDescribedAll", sum(r["result"] == "shown" for r in ran), len(ran))
    # The short comparison has no 429 answer; every other shown change also shows without it.
    share("nDescribedShort", sum(r["result"] == "shown" and not r["reason"].startswith("429") for r in ran), len(ran))
    put("nDescribedApi", sum(r["result"] == "shown" and "API version" in r["claim"] for r in ours))
    share("nDescribedOurs", sum(r["result"] == "shown" for r in ours), len(ours))


def practices():
    put("nReadProjects", f"{sum(len(projects_read(language)) for language in LANGUAGES):,}")
    put("nArchivedLibraries", sum(r["reason"].startswith("archived") for r in rows("../analysis/excluded.csv")))
    hand = rows("author_check_projects.csv")
    share("nHandNeither", sum(r["limit author"] == r["retries author"] == "no" for r in hand), len(hand))
    for r in rows("practices_summary.csv"):
        if r["language"] == "All" and r["question"] in ("fixed version or lock file", "update bot"):
            share({"f": "nLock", "u": "nBot"}[r["question"][0]], int(r["projects"]), int(r["of"]))
    reveal = rows("reveal.csv")
    failing = [r for r in reveal if r["failure"] == "1"]
    share("nShowRequests", sum(r["request"] == "1" for r in reveal), len(reveal))
    put("nOnlyFailure", sum(r["request"] == "0" for r in failing))
    for seconds, name in ((5, "Five"), (90, "Ninety")):
        share("nShowFaults" + name, sum(r[f"three faults {seconds} s"] == "1" for r in failing), len(failing))
    share("nShowMajor", sum(r["level"] == "major" and not r["old"].lstrip("v").startswith("0.") for r in reveal), len(reveal))
    repeats = [r for r in each("duplicates") if r["change"] == "repeats now"]
    share("nRepeats", len(repeats), len(repeats))
    put("nRepeatsKey", sum(bool(r["same_key"]) for r in repeats))
    put("nRepeatsPost", sum(r["method"] == "POST" for r in repeats))
    put("nRepeatsStop", sum(r["change"] == "no longer repeats" for r in each("duplicates")))
    put("nRepeatsMinor", sum(r["level"] != "major" for r in repeats))


def pilot():
    """The opening example and the 14 pairs of the pilot."""
    with open("../data/pilot_pairs.csv") as file:
        pairs = list(csv.DictReader(file))
    rq = next(r for r in pairs if r["project"] == "rq")
    changed = [r for r in pairs if r["call changed"] == "yes"]
    noticed = sum(int(r["fail after the update"]) > 0 for r in changed)
    put("nRqTests", rq["tests"])
    put("nRqCalling", rq["tests that call the library"])
    put("nPilotPairs", len(pairs))
    put("nPilotChanged", len(changed))
    put("nPilotNoticed", noticed)
    low, high = wilson(noticed, len(changed))
    put("nPilotCI", f"{100 * low:.0f}--{100 * high:.0f}")


def visibility():
    cases = [r for r in rows("visibility_final_*.csv") if r["real"] != "artefact"]
    failing = [r for r in cases if r["kind"] != "request"]
    for name, mine in (("Case", cases), ("CaseFail", failing), ("CaseReq", [r for r in cases if r["kind"] == "request"])):
        notes = Counter(r["notes"] for r in mine)
        share(f"n{name}Clear", notes["clear"], len(mine))
        share(f"n{name}Hint", notes["hint"], len(mine))
        share(f"n{name}None", notes["none"] + notes["no notes"], len(mine))
        share(f"n{name}Nowhere", sum(r["notes"] in ("none", "no notes") and r["commits"] in ("none", "no notes") for r in mine), len(mine))
    put("nCaseNoNotes", sum(r["notes"] == "no notes" for r in cases))
    put("nCaseReleases", len({(r["id"].split("-")[0], r["library"], r["new"]) for r in cases}))
    more = [r for r in failing if re.search(r"more: [^|]*write once_reset", r["change"])]
    share("nRepeatClear", sum(r["notes"] == "clear" for r in more), len(more))
    share("nCommitsOnly", sum(r["commits"] == "clear" and r["notes"] != "clear" for r in cases), len(cases))
    ready = [l for l in ("python", "node", "java", "go") if os.path.exists(f"../data/visibility_final_{l}.csv")]
    everything, _ = visibility_final.agreement(ready)
    for name, field in (("Notes", "notes"), ("Commits", "commits"), ("Rules", "rules")):
        same, k = visibility_final.kappa(everything[field])
        put(f"nAgree{name}", f"{100 * same:.0f}")
        put(f"nKappa{name}", f"{k:.2f}")
    checked = rows("author_check_notes.csv")
    read = resample.read_by_author()  # the result of RQ2 rests on these answers alone
    for name, code in (("Named", "clear"), ("Hinted", "hint"), ("Silent", "none"), ("NoNotes", "no notes")):
        share(f"n{name}", sum(answer == code for _, answer in read), len(read))
        low, high = resample.by_library((r["library"], answer == code) for r, answer in read)
        put(f"n{name}CI", f"{100 * low:.0f}--{100 * high:.0f}")
    first = {r["id"]: r["author"] for r in rows("author_check_notes.csv")}
    put("nNamedFirstPct", f"{100 * sum(first[r['id']] == 'clear' for r, _ in read) / len(read):.0f}")
    put("nReadPct", f"{100 * len(read) / len(cases):.0f}")
    words = {r["id"]: visibility_final.RULES[r["notes"]] for r in rows("visibility_rules_*.csv")}
    put("nWordsAgreePct", f"{100 * sum(words[r['id']] == answer for r, answer in read) / len(read):.0f}")
    for name, code in (("Notes", lambda x: x), ("Clear", lambda x: x == "clear")):
        pairs = [(code(r["author"]), code(r["reading before the check"])) for r in checked]
        same, k = visibility_final.kappa(pairs)
        share(f"nAuthor{name}", sum(x == y for x, y in pairs), len(pairs))
        put(f"nAuthor{name}Kappa", f"{k:.2f}")


def table_of_tests():
    """What the tests of the projects use, by language. A project with several updates counts once."""
    best = {}
    with open("../data/pairs.csv") as file:
        for r in csv.DictReader(file):
            if r["status"] == "tested":
                one = best.setdefault(r["now"], {"language": r["language"], "uses library": 0, "uses library and connects": 0})
                for key in ("uses library", "uses library and connects"):
                    one[key] = max(one[key], int(r[key] or 0))
    lines = []
    for language, name in (("python", "Python"), ("node", "Node.js"), ("java", "Java"), ("go", "Go")):
        rows = [r for r in best.values() if r["language"] == language]
        uses, connects = (sum(r[key] > 0 for r in rows) for key in ("uses library", "uses library and connects"))
        lines.append(f"{name} & {len(rows)} & {uses}{'*' if language == 'go' else ''} & {connects}\\\\")
    return "\n".join(lines) + "\n"


def main():
    checks()
    projects()
    practices()
    described()
    selection()
    reports()
    visibility()
    pilot()
    own_code()
    undone()
    other_packages()
    exposure()
    blind_test()
    for name, groups in (("nChanged", resample.changed_updates()), ("nCaseClear", resample.named_cases())):
        low, high = resample.interval(list(groups.values()))
        put(name + "ByLibrary", f"{100 * low:.1f}--{100 * high:.1f}")
    groups = resample.by_level()
    for key, name in (("Major", "major"), ("Minor", "minor"), ("Zero", "0.x")):
        put(f"nLevel{key}", sum(g[name][0] for g in groups))
        put(f"nLevel{key}Of", f"{sum(g[name][1] for g in groups):,}")
        put(f"nLevel{key}Pct", f"{100 * resample.share(groups, name):.1f}")
        put(f"nLevel{key}Quiet", f"{sum(g[name][1] - g[name][0] for g in groups):,}")
    ratio, low, high = resample.major_to_minor(groups)
    put("nLevelRatio", f"{ratio:.1f}")
    put("nLevelRatioCI", f"{low:.1f}--{high:.1f}")
    put("nLibrariesChangedPct", round(100 * sum(any(c for c, _ in g.values()) for g in groups) / len(groups)))
    out = Path(sys.argv[1]) / "numbers_rest.tex"
    out.write_text("% Written by analysis/paper_numbers.py\n" + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in NUMBERS.items()))
    (out.parent / "table_tests.tex").write_text(table_of_tests())
    print(out.read_text())


if __name__ == "__main__":
    main()
