# Proposal for protocol 1.21: a fix for open-web-calendar, built and run (T14)

**Status: approved 2026-11-24 as protocol 1.21** (approval in chat: "Approve 1.21"; draft a90351c).

open-web-calendar's owner invited a pull request for the fix in issue
niccokunzmann/open-web-calendar#1277 (reply 2026-11-24 12:25 UTC). Before one is
offered, the proposed change is built the way the project's CI builds it and
run on emulation and the Zero W. This is a check of a proposed fix, outside the
study's sample and analysis (like 1.19 and 1.20); its results go in section 4
of the report only.

## 1. Facts the predictions rest on (read 2026-11-24, before any build)

- Source: niccokunzmann/open-web-calendar `master` at
  092437dbfa3df532c624f59f518d7739db124279 (2026-11-17). Its `Dockerfile` is
  `FROM python:3.14-alpine`, adds piwheels as an extra index (`docker/pip.conf`),
  installs compilers, Rust, and the libxml2 and libxslt headers, and runs
  `pip install -r requirements.txt`. CI (`run-tests.yml`) builds it with
  `docker/setup-qemu-action@v3` and `docker/build-push-action@v7` for five
  platforms including `linux/arm/v6`, with no `QEMU_CPU`.
- The published `latest` (index `sha256:c01a3411…`, unchanged since the
  report) was built from an older commit on Python 3.13. Its only flagged
  files are 7 lxml modules from a `musllinux_1_2_armv7l` wheel; on the Zero W
  `import lxml._elementpath` is killed by SIGSEGV 5 of 5 (T11 extension).
- PyPI, for the versions `requirements/base.txt` pins: `lxml` 6.1.1 and
  `charset-normalizer` 3.4.9 have `cp314-cp314-musllinux_1_2_armv7l` wheels;
  `markupsafe` 3.0.3, `pyyaml` 6.0.3, and `cffi` 2.0.0 have no ARM wheels
  (sdist only); `bcrypt` 5.0.0 and `cryptography` 48.0.1 have only
  `manylinux` (glibc) ARMv7 wheels, which pip does not install on musl.
  piwheels has no `cp314` wheels for any of these seven (its newest are
  `cp313`, for Raspberry Pi OS).
- pip chooses wheels from the platform tag, `musllinux_1_2_armv7l` under
  QEMU's default CPU (studies T6, B1). `PIP_NO_BINARY` takes a comma-separated
  list and applies to every index.

## 2. The change (F)

In the `Dockerfile`, before the install `RUN`, `ARG TARGETVARIANT`; in the
`RUN`, after pip upgrades itself:

```sh
if [ "$TARGETVARIANT" = "v6" ]; then export PIP_NO_BINARY=lxml,charset-normalizer; fi
```

The list is the two packages section 1 finds with an installable ARMv7 wheel.
Saved as `lab/owc/fix.patch`.

## 3. Tests and expected results (written before any run)

`lab/harness/owcfix.py`. The source is cloned into a new temporary directory
at the commit above and removed after; the base image digest is recorded.

| | Test | Expected |
|---|---|---|
| B | build F: `docker buildx build --platform linux/arm/v6 --load`, QEMU default CPU, no cache, as CI does (one platform) | exit 0 |
| A | static check of B's file system (`docker export`, the study's scanner functions), with each installed package's wheel tags | no `incompatible` file; `mixed` only for musl's loader; no installed wheel tagged `armv7l` |
| T1 | image's own command (gunicorn), 60 s, 5 runs | running 5 of 5 on P2 and P4 |
| T2 | `python3 -c` importing `charset_normalizer.cd` and `.md`, and the 7 lxml modules, then printing `etree.tostring(etree.fromstring('<a>x</a>'))`; 120 s, 5 runs | exit 0 and `<a>x</a>`, 5 of 5 on P2 and P4 |
| T3 | `python3 -c "import open_web_calendar.app"` in `/app`, 120 s, 5 runs | exit 0, 5 of 5 on P2 and P4 |

Runs use run.docker_run's settings (`--network none`, no memory cap). The image
is moved to the Zero W with `docker save` and `docker load` and removed from
both machines after, unless it was there before. No stock build is made: the
published `latest`, already tested on the Zero W, is the stock result, and
section 1 shows the current `master` would still choose ARMv7 wheels for lxml
and charset-normalizer.

**What the result would show:** that the one-line change, built as the
project's CI builds it, gives an arm/v6 image with no ARMv7 code that starts
and runs its lxml and charset-normalizer code on the real chip.

## 4. Limits

- Built with the local `default` buildx builder (docker driver), not the
  `docker-container` builder CI creates; both run steps through the host's
  QEMU 8.2.2 binfmt handler, as in T6.
- Building lxml, and the packages that already build from source, under
  emulation is slow; the build has a 6-hour limit.
- T1 to T3 show that the image starts and the formerly ARMv7 code loads and
  runs; they do not test the calendar's features.
- Downloads: the source from GitHub, the base image from Docker Hub, packages
  from PyPI, piwheels, and Alpine, as the project's build does.

## 5. Order

Commit this proposal and the harness; get approval; B; A; T1 to T3 on P2, then P4; cleanup; notebook; draft the pull request.
