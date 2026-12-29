"""contract.py for a program that needs different answers: --reply names a file {"body": [["part of METHOD PATH", answer], ...]}."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tool"))
import contract  # noqa: E402

Plain = contract.Server


def server(fault, method, path, reply):
    answers = json.loads(reply)["body"]
    return Plain(fault, method, path, lambda m, p: json.dumps(next(a for part, a in answers if part in f"{m} {p}")).encode())


contract.Server = server
contract.main()
