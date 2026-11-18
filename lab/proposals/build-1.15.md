# Proposal for protocol 1.15: how T6, the build experiment, is run and what I expect

**Status: approved 2026-11-18 as protocol 1.15** (approval in chat: "Approve 1.15"; draft 9326cbc). T6 was approved in protocol 1.5 (gap review
item C3): "the same minimal arm/v6 image (`python:3.14-alpine` by digest, `pip
install markupsafe==3.0.4`) built four ways: default QEMU builder, builder with
`QEMU_CPU=arm1176`, default builder with `PIP_NO_BINARY=markupsafe`, and
natively on the Zero W", with the installed file, its build attributes, and T2
on P2 and P4. This proposal fixes the details and the expected outcomes before
any build. Nothing in it has been built or run.

## 1. Why

The study says images like C1 ship ARMv7 code because pip, run under QEMU's
default CPU, sees `armv7l` and installs the `armv7l` wheel. That is inferred
from the records, not shown. T6 changes one thing at a time (the CPU the build
runs on, or pip's choice of wheel) and holds everything else fixed.

## 2. Facts the predictions rest on (read before any build)

- **Base image:** `docker.io/library/python:3.14-alpine`, list
  `sha256:5862d971d1f0ae26b258cefa4e893556b1d3aba81bd2ff30888704ad378bab67`,
  arm/v6 manifest
  `sha256:3e2746a947c69b870a5bda04c854e37d3f07308ec6a7b7132764b8fc677a217c`
  (config `sha256:65b51fed...`, created 2026-11-05, Python 3.14.10, Alpine
  3.24.4 armhf). Pinned by the arm/v6 manifest digest.
- **What PyPI has for MarkupSafe 3.0.4** (151 files): for CPython 3.14 on 32-bit
  ARM Linux, `cp314-cp314-musllinux_1_2_armv7l` and `manylinux..._armv7l`
  wheels, and the sdist. **No armv6l wheel.** Hashes (SHA-256):
  - `markupsafe-3.0.4-cp314-cp314-musllinux_1_2_armv7l.whl`:
    `340cbb1957ba99929cbf19a75626d36ba1ae21d1730b287d1cf7f824a20c4fc7`
  - `markupsafe-3.0.4.tar.gz`:
    `2e9ad7dd851bf45fab9f75cbff4cb493fee9979e8d8c7c9c3ee119022518edd6`
- **That wheel's module** (`_speedups.cpython-314-arm-linux-musleabihf.so`,
  SHA-256 `8c5ca523...`, read with the pinned tools image): `Tag_CPU_arch` v7,
  Thumb-2, VFPv3-D16. Its first constructor, `frame_dummy`, starts with
  `f44f 5c80`, the same first instruction as C1's flagged file, which gave
  SIGSEGV on P4 with the PC at entry + 2 (1.13 section 4b). The same file (same
  hash) is in several tier 1 images (`netalertx` among them).
- **What `uname -m` QEMU reports** (QEMU 8.2.2, `linux-user/uname.c`,
  `cpu_to_uname_machine`): `armv7l` when the CPU has V7 (the default CPU), and
  `armv6l` for ARMv6 cores (arm1176). On the Zero W, `uname -m` is `armv6l`
  (read today).
- **pip's choice (my reading of `packaging.tags`, not checked in pip's source
  for this version):** the platform tag comes from `uname -m`; on `armv7l` it
  accepts `musllinux_1_2_armv7l`; on `armv6l` it accepts only `armv6l` tags,
  finds none, and builds the sdist.
- **What a source build produces:** Alpine 3.24's gcc (15.2.0) for armhf is
  configured `--with-arch=armv6kz --with-tune=arm1176jzf-s --with-fpu=vfpv2
  --with-float=hard` (aports `3.24-stable`, `main/gcc/APKBUILD` line 294). That
  default does not depend on the CPU the compiler runs on.
- **Zero W:** Docker 26.1.5 with buildx 0.13.1, 25 GB free (read today,
  read-only).

## 3. The builds

One Dockerfile for all four (`lab/build/Dockerfile`, committed before any
build):

```
FROM docker.io/library/python:3.14-alpine@sha256:3e2746a947c69b870a5bda04c854e37d3f07308ec6a7b7132764b8fc677a217c
ARG BUILD_QEMU_CPU
ARG PIP_NO_BINARY
COPY requirements.txt /t6/requirements.txt
RUN apk add --no-cache gcc musl-dev && apk info -v | sort > /t6/apk.txt
RUN if [ -n "$BUILD_QEMU_CPU" ]; then export QEMU_CPU="$BUILD_QEMU_CPU"; fi; \
    uname -m > /t6/uname.txt && \
    pip install --no-cache-dir --require-hashes -r /t6/requirements.txt \
        --report /t6/pip-report.json -v > /t6/pip.log 2>&1
```

`requirements.txt` holds `markupsafe==3.0.4` with both hashes above, so pip can
take either the wheel or the sdist and nothing else. The compiler is installed
in all four builds, so a source build is possible in each. The only variables
are the build CPU and `PIP_NO_BINARY`. `QEMU_CPU` is set only in that `RUN`
step, not in the image, so the built image runs the same on every platform. On
the Zero W it is unset, and QEMU is not involved.

| Build | Where | CPU the build runs on | Extra |
|---|---|---|---|
| B1 | workstation, `docker buildx build --platform linux/arm/v6 --load` | QEMU default | none |
| B2 | workstation, same | QEMU arm1176 | `--build-arg BUILD_QEMU_CPU=arm1176` |
| B3 | workstation, same | QEMU default | `--build-arg PIP_NO_BINARY=markupsafe` |
| B4 | Zero W, `docker build --platform linux/arm/v6` | real ARM1176 | none |

Each image is tagged `armv6study-t6:b<n>` and saved as a tar
(`lab/tools/images/`, not committed, hash recorded). B1 to B3 are loaded onto
both boards and B4 onto the workstation and the Zero 2 W (`docker save` /
`docker load`, through SSH for the boards). On the boards, the build context goes in a
temporary directory that is removed after. Test images are removed at the end
from every machine they were loaded on, and preexisting images are never
removed. Build cache that B4 leaves on the Zero W is recorded (`docker system
df`) and not pruned, since pruning could remove other cache.

## 4. What is recorded per build

- From the image: `/t6/uname.txt`, `/t6/pip-report.json` (which file pip
  installed, with its URL and hash), `/t6/pip.log`, `/t6/apk.txt`.
- The installed `_speedups` module: SHA-256, `readelf -A` attributes,
  `disasm.py` counts, and the first instruction of `frame_dummy`.
- **T2**, 5 runs each on P1, P2, P3, and P4: `python3 -c "import
  markupsafe._speedups"`, `run.docker_run` settings, 120 s limit, as C1's T2.
  Plus one functional line after the import, `print(markupsafe.escape('<a>'))`,
  to show the C code runs, not only loads. Expected output: `&lt;a&gt;`.

Records: `lab/runs/<date>-t6-<build>-<platform>-<n>/` plus
`lab/build/<build>/` for the build files.

## 5. Expected (written before any build)

| Build | `uname -m` in build | pip installs | `_speedups` attributes | T2 P1 | T2 P2 | T2 P3 | T2 P4 |
|---|---|---|---|---|---|---|---|
| B1 | `armv7l` | the `musllinux_1_2_armv7l` wheel (hash `340cbb19...`) | v7, Thumb-2, VFPv3-D16 (file `8c5ca523...`) | ok | SIGILL | ok | **SIGSEGV** |
| B2 | `armv6l` | sdist, built | v6KZ, no Thumb-2 | ok | ok | ok | ok |
| B3 | `armv7l` | sdist, built (`PIP_NO_BINARY`) | v6KZ, no Thumb-2 | ok | ok | ok | ok |
| B4 | `armv6l` | sdist, built | v6KZ, no Thumb-2 | ok | ok | ok | ok |

- B1 on P4: SIGSEGV because its `frame_dummy` starts like C1's. SIGILL would
  disprove that link to C1.
- "ok": exit 0 and the expected output line.
- The `Tag_CPU_arch` I expect for B2 to B4 is `v6KZ` (from gcc's
  `--with-arch=armv6kz`); `readelf` may print it as `v6KZ` or `v6K`. Either
  counts, and the record keeps the exact string.
- B2, B3, and B4's modules: same attributes. I make no prediction about whether
  their bytes are identical.

**What the result would show:** B1 against B2 isolates the build CPU (only
`QEMU_CPU` differs). B1 against B3 isolates pip's wheel choice. B4 shows that a
native build avoids the problem with no settings at all.

## 6. Limits

- Network during the build: `apk` and pip fetch from Alpine's and PyPI's
  mirrors. pip's files are pinned by hash; Alpine's packages are not (recorded
  in `apk.txt`).
- One package, one Python version, one base image. The result shows the
  mechanism, not how often it happens (T7 and T8 cover that).
- The `packaging` reading in section 2 is mine; B1's and B2's `uname.txt` and
  `pip-report.json` test it.

## 7. Order

1. This proposal approved and committed, protocol version 1.15.
2. `lab/build/Dockerfile` and `requirements.txt` committed.
3. B1 to B3 on the workstation, then B4 on the Zero W (through `batch`'s ready
   check before it).
4. Static records per build, then T2 on P1 to P4.
5. Notebook entry and analysis against section 5.
