# real

Runs against real Redis, MinIO, and Elasticsearch servers.

| Script | What it does |
|---|---|
| `compare.py` | Compare the behaviour under faults against a real server with the behaviour against our test server. |
| `put.py` | Create the bucket and the small objects that the clients read: python put.py HOST:PORT (keys minioadmin/minioadmin). |
| `run_real.py` | Repeat selected confirmed changes against real servers instead of the local test server. |
