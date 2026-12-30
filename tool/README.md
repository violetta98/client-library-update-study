# See what an update changes before you merge it

`contract.py` runs your program against a local server and writes down what it sends and how it acts when the service
fails. Copy `contract.py`, `../harness/server.py`, and `../analysis/compare.py` into one folder of your repository; they need only
Python 3.10 or newer. After an update, run the check: it prints every difference and exits with 1.
Your program can be written in any language. It only has to take the address of the service from `SERVICE_URL`.

    pip install "mixpanel==4.6.0"
    python contract.py record contract.json --reply example/reply.json -- python example/track.py
    pip install "mixpanel==4.7.0" "urllib3<2"
    python contract.py check contract.json --reply example/reply.json -- python example/track.py

Example, Mixpanel client 4.6.0 to 4.7.0 (4.7.0 needs urllib3 below 2). It is a minor update, and tests with a mocked service pass:

    request, 0: body meaning data $.properties.$insert_id: None -> "UUID"      (one of six lines about the body)
    the service answers 503: 1 request(s), over after 0.03 s, error -> 5 request(s), over after 3.53 s, error
    the service answers 429, Retry-After: 2: 1 request(s), over after 0.03 s, error -> 5 request(s), over after 8.04 s, error
    every connection drops: 1 request(s), over after 0.03 s, error -> 5 request(s), over after 3.53 s, error
    the first connection drops after the request arrived: 1 request(s), over after 0.02 s, error -> 2 request(s), over after 0.02 s, success

The last line is the one to look at: the service has already received the event and now gets it twice. The first line shows
that the new version also adds a key, `$insert_id`, by which the service can recognise the copy. Many clients send no such key.

## In the build, so that nobody has to remember it

Set a time limit and the number of attempts in your code first. Then let the build test your own rules:

    python contract.py rules contract.json --attempts 3 --limit 20 --once -- python track.py

The step fails if the request is not the saved one, if one call sends more than three requests, if it is not over after
20 seconds, or (`--once`) if a request is sent again after its answer was lost. `example/service-rules.yml` runs this for every
pull request, also for those of Dependabot and Renovate. If the new behaviour is wanted, record the contract again.
A program without a time limit fails at once, and it should: mixpanel 4.6.0 and 4.7.0 both wait without end by default.

The check takes as long as the slowest failure (`--limit`, 90 seconds). Use test credentials: the file holds the headers.
If the library writes its own version into the request, give it with `--version`, for example
`--version "$(python -c 'import mixpanel; print(mixpanel.__version__)')"`; otherwise every update looks like a change.
The server speaks plain HTTP and Redis; TLS and HTTP/2 are not covered.
