"""mozilla-services/markus: show what the Datadog backend sends for one counter. It is a UDP datagram, not an HTTP request."""
import socket

from markus.backends.datadog import DatadogMetrics
from markus.main import MetricsRecord

agent = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
agent.bind(("127.0.0.1", 0))
agent.settimeout(3)
backend = DatadogMetrics({"statsd_port": agent.getsockname()[1]})
backend.emit(MetricsRecord("incr", "k", 1, ["a:b"]))
print(backend.client.socket.type, agent.recv(999))
