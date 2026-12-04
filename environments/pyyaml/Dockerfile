FROM python:3.10.9-slim-bullseye@sha256:76dd18d90a3d8710e091734bf2c9dd686d68747a51908db1e1f41e9a5ed4e2c5

RUN apt-get update && \
    apt-get -y install procps && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pyyaml==6.0