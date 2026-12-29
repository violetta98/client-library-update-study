"""open-traffic-generator/snappi: ask the traffic generator for its version with telemetry switched on; the span goes out when the program ends."""
import os

import snappi

url = os.environ["SERVICE_URL"]
print(snappi.api(location=url, otel_collector=url + "/v1/traces").get_version())
