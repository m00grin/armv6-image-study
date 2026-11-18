# Protocol 1.15, T6 build experiment (proposals/build-1.15.md, section 3).
# One Dockerfile for builds B1 to B4; only BUILD_QEMU_CPU and PIP_NO_BINARY vary.
FROM docker.io/library/python:3.14-alpine@sha256:3e2746a947c69b870a5bda04c854e37d3f07308ec6a7b7132764b8fc677a217c
ARG BUILD_QEMU_CPU
ARG PIP_NO_BINARY
COPY requirements.txt /t6/requirements.txt
RUN apk add --no-cache gcc musl-dev && apk info -v | sort > /t6/apk.txt
RUN if [ -n "$BUILD_QEMU_CPU" ]; then export QEMU_CPU="$BUILD_QEMU_CPU"; fi; \
    uname -m > /t6/uname.txt && \
    pip install --no-cache-dir --require-hashes -r /t6/requirements.txt \
        --report /t6/pip-report.json -v > /t6/pip.log 2>&1
