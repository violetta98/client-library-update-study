# docker build -t client-update-pilot projects/pilot
FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends redis-server libmemcached-dev libcurl4-openssl-dev libssl-dev memcached && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv && useradd -m tester
