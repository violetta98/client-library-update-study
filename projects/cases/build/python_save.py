"""tool/contract.py unchanged, but the measurement of every run is also saved. Usage: python_save.py SAVED.json record|check|rules ...
The variable TOOL names the folder of contract.py: tool (default), or tool2 for the corrected version of 28 December 2026.
ANSWER_STATUS is the status of the normal answer if 200 does not suit: the client of Kubernetes reads the answer to a POST only if it is 201."""
import functools
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / os.environ.get("TOOL", "tool")))
import contract  # noqa: E402

saved = Path(sys.argv.pop(1))
measure = contract.measure


async def measure_and_save(command, args):
    result = await measure(command, args)
    saved.write_text(json.dumps(result, indent=1) + "\n")
    return result

contract.measure = measure_and_save
if os.environ.get("ANSWER_STATUS"):
    contract.Server = functools.partial(contract.Server, status=lambda method, path: int(os.environ["ANSWER_STATUS"]))
contract.main()
