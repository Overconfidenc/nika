FROM ubuntu:noble AS runtime

USER root
WORKDIR /nika

RUN apt-get update && apt-get install -y --no-install-recommends \
        tini \
        ca-certificates \
        curl \
        python3 \
        python3-venv \
        libcurl4 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /nika/requirements.txt
RUN python3 -m venv /nika/.venv \
    && /nika/.venv/bin/pip install --no-cache-dir -r /nika/requirements.txt

# Runtime binaries and headers. Conan (conan.ostis.net) is not used: its TLS
# handshake fails, and these releases match the versions in conanfile.py.
RUN curl -fsSL -o /tmp/sc-machine.tar.gz \
        https://github.com/ostis-ai/sc-machine/releases/download/0.10.4/sc-machine-0.10.4-Linux.tar.gz \
    && mkdir -p /nika/install/sc-machine \
    && tar -xzf /tmp/sc-machine.tar.gz -C /nika/install/sc-machine --strip-components 1 \
    && rm -f /tmp/sc-machine.tar.gz

RUN curl -fsSL -o /tmp/scl-machine.tar.gz \
        https://github.com/ostis-ai/scl-machine/releases/download/0.3.1/scl-machine-0.3.1-Linux.tar.gz \
    && mkdir -p /nika/install/scl-machine \
    && tar -xzf /tmp/scl-machine.tar.gz -C /nika/install/scl-machine --strip-components 1 \
    && rm -f /tmp/scl-machine.tar.gz

FROM runtime AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
        cmake \
        build-essential \
        ninja-build \
        nlohmann-json3-dev \
        libcurl4-openssl-dev \
    && rm -rf /var/lib/apt/lists/*

COPY . /nika
RUN cmake -S /nika -B /nika/build/Release -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_PREFIX_PATH="/nika/install/sc-machine;/nika/install/scl-machine" \
    && cmake --build /nika/build/Release

FROM runtime AS final

COPY --from=builder /nika/scripts /nika/scripts
COPY --from=builder /nika/build/Release /nika/build/Release
RUN chmod +x /nika/scripts/docker_entrypoint.sh

WORKDIR /nika
EXPOSE 8090
ENTRYPOINT ["/usr/bin/tini", "--", "/nika/scripts/docker_entrypoint.sh"]
