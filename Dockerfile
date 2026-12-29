FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git libcurl4-openssl-dev libssl-dev redis-server \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv pytest packaging urllib3 \
    && uv python install 3.10 && ln -s "$(uv python find 3.10)" /usr/local/bin/python3.10
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /study
