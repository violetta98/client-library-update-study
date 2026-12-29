# analysis

From the recordings to the tables. `all.sh` calls the scripts in the right order; each one can also be run alone.

| Script | What it does |
|---|---|
| `again.py` | See whether the counted changes come back in another run (another language version, another day). |
| `all.sh` | Compute every table and number of the paper from the raw recordings. |
| `archived.py` | Ask GitHub which of the studied repositories are archived: the libraries and all projects of RQ3 and RQ4. |
| `between_notes.py` | Step 3: add the texts published in between to ../data/notes_LANGUAGE.jsonl, except those that appeared after the new release. |
| `between_texts.py` | Step 2: fetch the release texts of these repositories from the open catalogue ecosyste.ms. |
| `between_versions.py` | Step 1: which versions were published between the last old and the first new release? Registries only. |
| `build_summary.py` | Summarise the test in the build of real projects (projects/cases/build/LANG_results.csv). |
| `check_complete.py` | Check that every finished batch contains every planned run. |
| `check_detection.py` | Positive and negative control of the comparison, on the real recordings. |
| `check_numbers.py` | Stop if numbers of the paper contradict each other: sums, highlights, README, and leftovers from older runs. |
| `check_rich.py` | Do the confirmed changes under 503 and 429 also appear with detailed error bodies? |
| `check_tags.py` | Do the release notes belong to the right package? The tag that we read must be as old as the published package. |
| `check_test.py` | Score the blind test of the simple check (plan_check.py): how many changes does one short run show, and how often is it wrong? |
| `collect_notes.py` | Collect what a software engineer could have read about each release that changed the behaviour. |
| `compare.py` | Decide whether two releases of a library behave differently. |
| `confirm.py` | Decide with five repetitions on each side which differences of the main run are real. |
| `consequences.py` | What do the counted changes consist of, and how much does the main share depend on our rules? |
| `described_check.py` | Show what the check sees in the changes that maintainers described (list: ../data/described.csv). |
| `duplicates.py` | When the answer to a write is lost, is the write sent again? And could the service recognise the copy? |
| `explicit.py` | Do an explicit time limit and number of retries help? Every library whose behaviour under failure changed, one update of each. |
| `exposure.py` | How many public repositories depend on the libraries whose updates start to repeat a write? |
| `general_clients.py` | Share of changed updates with and without general HTTP clients, which belong to no single service. |
| `https_compare.py` | Does the verdict on an update change if the server speaks HTTPS? Same sample updates, HTTP run against HTTPS run. |
| `https_repeat.py` | The updates whose HTTP and HTTPS runs differed, measured five times each: is there a change over HTTP, and over HTTPS? |
| `interfaces_summary.py` | How often does a comparison of public interfaces warn, for changed and for other updates of the sample? |
| `level_model.py` | Do major updates change the communication more often, when updates of one library or company are not independent? |
| `origin.py` | Does a change come from the library itself or from another package that was installed with it? |
| `own_code.py` | Join the results of the projects' own code (projects/cases/own) with the tests of the same projects. |
| `pairs_summary.py` | Summarise the tests of the projects with the old and the new library version. |
| `paper_file.py` | Collect the numbers and table rows that the paper uses in one file. |
| `paper_numbers.py` | Write every number of RQ1 (checks), RQ3 and RQ4 that the paper mentions as a LaTeX command. |
| `pilot_summary.py` | The 14 pairs of the pilot: does the project's own call change, and do its tests notice? |
| `plan_bisect.py` | Find the exact release of every confirmed change, round by round, and prepare the test of its origin. |
| `plan_check.py` | Draw updates for the blind test of the simple check: per language 30 counted updates and 60 others, at random. |
| `plan_explicit.py` | Choose the updates for the test with explicit settings: one update of every library with a confirmed change under a fault. The first round had 15 libraries per language, drawn at random. |
| `plan_https.py` | Draw 15 counted and 15 other updates per language from the blind sample, to repeat them over HTTPS. |
| `plan_repeats.py` | List the cells that must be repeated: both sides of every difference found in the main run. |
| `plan_rich.py` | Plan the check with detailed error bodies: both sides of every confirmed change under 503 or 429, three repetitions. |
| `plan_runtime.py` | Plan one more run of every confirmed change on another version of Python, Node.js, Java or Go. |
| `practices_summary.py` | Count how the projects that were read protect themselves. Only projects whose code really uses the library count. |
| `project_check.py` | Does the comparison of tool/contract.py show the update in the projects' own calls? Fresh runs, made as step 3 of protocol/BUILD_TEST.md. |
| `publishers.py` | Who decides how a library behaves? Libraries of one publisher often share code or a common decision. |
| `resample.py` | Intervals that respect that releases of one library belong together: draw whole libraries again, 10,000 times. |
| `reveal.py` | Which simple check would have shown each counted update before it was merged? |
| `summary.py` | Numbers and tables of RQ1 for the paper. |
| `transitions.py` | Compare neighbouring versions and write one row per transition and operation. |
| `undone.py` | Which changes of the number of attempts or the waiting time does the same library undo in a later release? |
| `version_counts.py` | Count the versions that we tried and those in which at least one operation could be measured. |
| `visibility_code.py` | Code by fixed rules whether the notes of a release tell about its change. Nobody judges anything here. |
| `visibility_final.py` | Compare the two first codings and the rules, and join the settled answers. |
| `visibility_units.py` | List what a software engineer would have to learn from the notes: one row per release and kind of change. |
