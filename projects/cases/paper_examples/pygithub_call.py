"""One GitHub call. Usage: python pygithub_call.py default|two|none|ghretry read|write   (run by ../../../tool/contract.py record)"""
import os, sys, github
kind = {"default": {}, "two": {"retry": 2}, "none": {"retry": None}}
if sys.argv[1] == "ghretry":
    from github import GithubRetry
    kind["ghretry"] = {"retry": GithubRetry(total=2)}
g = github.Github("t", base_url=os.environ["SERVICE_URL"], timeout=5, **kind[sys.argv[1]])
repo = g.get_repo("a/b", lazy=True)
repo.create_issue("x") if sys.argv[2] == "write" else g.get_user("a").login
