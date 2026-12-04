FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391 AS builder

ARG PLINK_VERSION="2.00a5.10"

RUN apt-get update && apt-get install -y wget build-essential liblapack-dev libatlas-base-dev zlib1g-dev

RUN wget "https://github.com/chrchang/plink-ng/archive/refs/tags/v${PLINK_VERSION}.tar.gz" -P /opt 

WORKDIR /opt/

RUN tar -xvf v${PLINK_VERSION}.tar.gz && \
    cd plink-ng-${PLINK_VERSION}/2.0/build_dynamic && \
    make

FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

ARG PLINK_VERSION="2.00a5.10"

RUN apt-get update && apt-get -y install liblapack3

COPY --from=builder /opt/plink-ng-${PLINK_VERSION}/2.0/build_dynamic/plink2 /usr/local/bin