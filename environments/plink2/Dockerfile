FROM ubuntu:24.04@sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18 AS builder

ARG PLINK_VERSION="2.00a5.10"

RUN apt-get update && apt-get install -y wget build-essential liblapack-dev libatlas-base-dev zlib1g-dev

RUN wget "https://github.com/chrchang/plink-ng/archive/refs/tags/v${PLINK_VERSION}.tar.gz" -P /opt 

WORKDIR /opt/

RUN tar -xvf v${PLINK_VERSION}.tar.gz && \
    cd plink-ng-${PLINK_VERSION}/2.0/build_dynamic && \
    make

FROM ubuntu:24.04@sha256:b70dd3c4c01054b2d52f59986b17a9b070612a0a8eee1bc8a8dde885bd120e18

ARG PLINK_VERSION="2.00a5.10"

RUN apt-get update && apt-get -y install liblapack3

COPY --from=builder /opt/plink-ng-${PLINK_VERSION}/2.0/build_dynamic/plink2 /usr/local/bin