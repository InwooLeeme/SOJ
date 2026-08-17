FROM dmoj/runtimes-tier1:aarch64-latest

ARG DMOJ_JUDGE_TAG=master

RUN mkdir -p /judge /problems \
    && cd /judge \
    && curl -L "https://github.com/DMOJ/judge-server/archive/${DMOJ_JUDGE_TAG}.tar.gz" \
       | tar -xz --strip-components=1 \
    && python3 -m venv --prompt=DMOJ /env \
    && /env/bin/pip3 install cython setuptools \
    && /env/bin/pip3 install -e . \
    && /env/bin/python3 setup.py develop \
    && HOME=~judge . ~judge/.profile \
    && runuser -u judge -w PATH -- /env/bin/dmoj-autoconf -V \
       > /judge-runtime-paths.yml

ENTRYPOINT ["/usr/bin/tini", "--", "/judge/.docker/entry"]
