# selection

How the libraries were chosen. `screen.py` and `decide.py` make the Python list; the lists of the other languages are in `languages/`. `by_words.py` chooses in all four languages by fixed words, as a check.

| Script | What it does |
|---|---|
| `by_words.py` | Select client libraries by fixed rules only: popularity, release dates, and words in the name and the description. |
| `decide.py` | Record the manual selection decisions (rules 4-6) with one reason per package. |
| `screen.py` | Screen the most downloaded PyPI packages with the automatic selection rules. |
