"""One event sent with the Mixpanel client: what the program does for real, but with the address of the local server."""
import os

import mixpanel

consumer = mixpanel.Consumer(events_url=os.environ["SERVICE_URL"] + "/track")
mixpanel.Mixpanel("token", consumer=consumer).track("user", "payment")
