"""contract.py for a service that answers with an event stream; everything else is unchanged."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tool"))
import contract  # noqa: E402

Plain = contract.Server
contract.Server = lambda fault, method, path, reply: Plain(fault, method, path, reply, {"Content-Type": "text/event-stream"})
contract.main()
