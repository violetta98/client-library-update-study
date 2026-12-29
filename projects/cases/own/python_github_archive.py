"""justintime50/github-archive: create its main object, which asks GitHub for the current user."""
import os

from github_archive import GithubArchive

GithubArchive(token="x", users="a", clone=True, base_url=os.environ["SERVICE_URL"])
