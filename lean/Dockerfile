FROM ubuntu:24.04
ARG MATHLIB_COMMIT=0df444a360eaa60ab8c11dca51a86af692955474
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl git zstd unzip python3 && rm -rf /var/lib/apt/lists/*
ENV ELAN_HOME=/opt/elan
ENV PATH=/opt/elan/bin:$PATH
RUN curl --fail --location --retry 5 \
    https://github.com/leanprover/elan/releases/download/v4.1.2/elan-x86_64-unknown-linux-gnu.tar.gz \
    -o /tmp/elan.tar.gz \
    && tar xzf /tmp/elan.tar.gz -C /tmp \
    && /tmp/elan-init -y --no-modify-path --default-toolchain leanprover/lean4:v4.33.1 \
    && rm /tmp/elan.tar.gz /tmp/elan-init
RUN elan toolchain install leanprover/lean4:v4.33.1
WORKDIR /opt/mathlib
RUN git init && git remote add origin https://github.com/leanprover-community/mathlib4.git \
    && git fetch --depth 1 origin ${MATHLIB_COMMIT} && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${MATHLIB_COMMIT}"
RUN --mount=type=cache,target=/root/.cache/mathlib \
    (lake exe cache get || (sleep 3 && lake exe cache get) || (sleep 5 && lake exe cache get) || lake build Mathlib) \
    && test -f /opt/mathlib/.lake/build/lib/lean/Mathlib.olean \
    && chmod -R a+rX /opt/mathlib /opt/elan
COPY lean/prepare.py /opt/prepare.py
RUN python3 /opt/prepare.py && chmod a+r /opt/lean-path
ENV LEAN_BINARY=/opt/elan/toolchains/leanprover--lean4---v4.33.1/bin/lean
COPY lean/entrypoint.py /opt/verify.py
LABEL org.leanbenchmark.toolchain="leanprover/lean4:v4.33.1"
LABEL org.leanbenchmark.mathlib="0df444a360eaa60ab8c11dca51a86af692955474"
LABEL org.leanbenchmark.protocol="length-v1-path-v1"
USER 10001:10001
ENTRYPOINT ["python3", "/opt/verify.py"]
