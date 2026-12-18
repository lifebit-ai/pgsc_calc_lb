FROM debian:bullseye-slim@sha256:e5b6442dd2e9684cf5e87d8338b5968f3b348636fc0be6d7850a381e3731a2bd

RUN apt-get update && \
    apt-get -y install zstd=1.4.8+dfsg-2.1 procps && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
