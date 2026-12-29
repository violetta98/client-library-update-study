# projects

Dependent projects. `project.py` has one part per language, each with the steps prepare and test. `cases/` holds the short programs that start the projects' own calls.

| Script | What it does |
|---|---|
| `candidates.py` | Find public projects that use a library with a confirmed change. |
| `collect_metadata.py` | Save dependencies and repository links of the most downloaded PyPI packages. |
| `plan_own_code.py` | Draw the projects whose own code is run against the test server: ten tested projects per language, at random. |
| `plan_pairs.py` | List the project-update pairs to try: for each confirmed change, its candidate projects in random order. |
| `practices.py` | Read many projects without running them: how do they protect themselves against a changed client? |
| `project.py` | Prepare one project with the old and the new library version and run its own tests. |
| `run_pairs.py` | Run project-update pairs, each in its own containers, until every update has enough usable projects. |
