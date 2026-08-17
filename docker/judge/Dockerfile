FROM dmoj/runtimes-tier1:aarch64-latest

ARG DMOJ_JUDGE_COMMIT=5ef74c5d6cad9efb2e86a5bb8ff2c90aaa6e435c

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /judge /problems \
    && cd /judge \
    && git init \
    && git remote add origin https://github.com/DMOJ/judge-server.git \
    && git fetch --depth 1 origin "${DMOJ_JUDGE_COMMIT}" \
    && git checkout --detach FETCH_HEAD \
    && python3 -m venv --prompt=DMOJ /env \
    && /env/bin/pip3 install cython setuptools \
    && /env/bin/pip3 install -e . \
    && HOME=~judge . ~judge/.profile \
    && runuser -u judge -w PATH -- /env/bin/dmoj-autoconf -V \
       > /judge-runtime-paths.yml

ENTRYPOINT ["/usr/bin/tini", "--", "/judge/.docker/entry"]
