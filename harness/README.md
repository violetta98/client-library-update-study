# harness

The local server, the runner, and the Python calls. `adapters.py`, `pilot_adapters.py`, and `explicit.py` are long because they are lists: a few lines for each library, independent of each other.

| Script | What it does |
|---|---|
| `adapters.py` | One read and one write per library, using its public API and default settings. |
| `explicit.py` | The calls of adapters.py with a time limit of 5 seconds and 2 retries (or none, see RETRIES), set through the public options of each library. |
| `install.py` | Choose versions and install each one into its own directory. |
| `pilot_adapters.py` | Adapters for the 28 Python libraries that were already in the pilot. |
| `responses.py` | Successful responses. Many clients check the answer, so each gets the fields it needs. |
| `run.py` | Run library versions against the local server and save what it received. |
| `server.py` | Local HTTP server that records every request and injects one fault. |
| `test_server.py` | Tests of the harness itself, with clients whose behaviour is known. |
