"""Put one task into a queue; with --fixed the client does not repeat a command."""
import sys

from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from rq import Queue

settings = {"retry": Retry(NoBackoff(), 0)} if "--fixed" in sys.argv else {}
Queue("payments", connection=Redis(port=7000, **settings)).enqueue("shop.charge", 1)
