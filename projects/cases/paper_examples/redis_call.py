"""One Redis command. Usage: python redis_call.py Redis|url read|write   (run by ../../../tool/contract.py record --redis)"""
import os, sys, redis
url = os.environ["SERVICE_URL"]
r = redis.Redis(port=int(url.rsplit(":", 1)[1])) if sys.argv[1] == "Redis" else redis.Redis.from_url(url)
r.incrby("n", 1) if sys.argv[2] == "write" else r.get("n")
