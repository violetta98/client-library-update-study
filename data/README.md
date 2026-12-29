# Tables

LANGUAGE stands for `python`, `node`, `java`, or `go`. The scripts in `analysis/` write most of these files again;
files marked with * are input that was collected or read once.

| File | Content | Used for |
|---|---|---|
| `versions_plan.jsonl`, `versions_pilot.jsonl` * | the Python versions of the main run and of the pilot | RQ1 |
| `LANGUAGE_transitions.csv` | every update that was measured, one row per call | RQ1 |
| `LANGUAGE_changes.csv` | differences in the first run | RQ1 |
| `LANGUAGE_confirmed.csv` | the same differences after five repetitions; `counted` says whether RQ1 counts them | RQ1 |
| `LANGUAGE_exact.csv` | the exact release of each change | RQ1 |
| `LANGUAGE_control.csv` | two runs of the same version | RQ1 |
| `LANGUAGE_unmeasurable.csv` | versions that could not be measured, with the reason | RQ1 |
| `releases_LANGUAGE.json` * | release dates from the package registries | RQ1 |
| `duplicates_LANGUAGE.csv` | updates that start or stop to repeat a write | RQ1 |
| `consequences.csv`, `undone.csv`, `publishers.csv` | kinds of change; changes that are reversed later; changes by company | RQ1 |
| `adapter_effects.csv` * | differences that came from our own programs and are not counted | RQ1 |
| `origin_LANGUAGE*` | does a change come from the library or from another package? | RQ1 |
| `runtime_LANGUAGE.csv`, `real_LANGUAGE.csv`, `https_check.csv` | repetitions with newer languages, real servers, and HTTPS | checks |
| `visibility_LANGUAGE.csv` | the cases of RQ2: one kind of change in one release | RQ2 |
| `visibility_a_*`, `visibility_b_*`, `visibility_settled_*` * | the two first codings and the decisions where they differ; how they were made is described on Zenodo | RQ2 |
| `visibility_final_LANGUAGE.csv` | all cases with the prepared answers; the paper uses the author's answers in `author_check_notes.csv` | RQ2 |
| `visibility_numbers_LANGUAGE.csv` | the number of each case, so that numbers stay the same when a case is added | RQ2 |
| `visibility_rules_LANGUAGE.csv` | the script that looks for fixed words | RQ2 |
| `pairs.csv` | the tests of each project with the old and the new version | RQ3 |
| `noticed_causes.csv` * | the projects whose tests failed, and why | RQ3 |
| `own_code.csv` * | the projects' own calls before and after the update | RQ3 |
| `practices_*` | time limits, retries, fixed versions, and update bots in projects | RQ3 |
| `reported_problems.csv` * | public reports, next to the change that we measured | RQ3 |
| `check_test.csv`, `project_check.csv`, `described_result.csv` | the three tests of the comparison | RQ4 |
| `explicit.csv` | the effect of a time limit and a number of retries | RQ4 |
| `interfaces_LANGUAGE.jsonl` * | what the tools that compare interfaces report | RQ4 |
| `author_check_*.csv` * | the author's own answers in the manual checks | checks |
| `screening_auto.csv`, `screening_manual.csv` * | the 2,000 most downloaded Python packages: result of the script, and the reason for each package that was read | selection |
| `packages_LANGUAGE.csv` *, `selected_by_words.csv` | names and descriptions of popular packages, and a selection by fixed words alone | selection |
| `archived.csv` *, `version_counts.csv` | archived repositories, which are left out; versions tried and measured | checks |
| `joint_releases.csv` * | releases of one service in several languages | RQ1 |
| `explicit0_*`, `explicit_*_notes.csv` * | which settings the libraries offer | RQ4 |
| `exposure.csv` * | public repositories that depend on the libraries that start to repeat a write | RQ1 |
| `own_code_sample.csv`, `pilot_pairs.csv` | the projects drawn for their own calls; the projects of the pilot | RQ3 |
| `described.csv`, `described_judged.csv` * | changes that maintainers describe | RQ4 |
| `check_sample.csv`, `reveal.csv` | the drawn updates; what each check shows | RQ4 |
| `summary.csv`, `checks.csv` | the main numbers; the results of the checks | all |
| `node_ranges.csv` * | allowed versions in Node.js projects that write them in another file | RQ3 |
