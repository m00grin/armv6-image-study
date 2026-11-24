# Proposal for protocol 1.22: the open-web-calendar fix, with piwheels removed (T14)

**Status: approved 2026-11-24 as protocol 1.22** (approval in chat: "Approve 1.22"; draft 5544610).

1.21 showed that building lxml and charset-normalizer from source on arm/v6
works on the Zero W (T2 5 of 5), but the app on the project's current `master`
cannot start on arm: pip takes cryptography from piwheels as a glibc wheel that
Alpine cannot load (`lab/owc/results-1.21.md`). Here the pull request's full
change is built for arm/v6 and arm/v7, and checked natively on amd64 first, so
the pull request claims only what was run. Outside the study's sample and
analysis, like 1.21.

## 1. Facts the predictions rest on (read 2026-11-24, before any build)

- `master` is still 092437dbfa3df532c624f59f518d7739db124279; GitHub code
  search finds piwheels and `pip.conf` only in `Dockerfile` (`COPY docker/pip.conf
  /etc/pip.conf`, under the comment "make pip also use piwheels") and
  `docker/pip.conf` (one `extra-index-url`).
- piwheels has only `linux_armv6l` and `linux_armv7l` wheels for the compiled
  pins (built for Raspberry Pi OS, glibc), plus one `py3-none-any`
  charset-normalizer wheel. The only one pip can install on Python 3.14 is
  cryptography 48.0.1's `cp313-abi3` wheel (`abi3` works on later versions);
  the others are for cp39, cp311, or cp313 only.
- In 1.21's build, that wheel was the only platform wheel installed that was
  not built from source in the build (`F/static.json`, `F/build.log`).
- The published `latest` images (Python 3.13) built cryptography 45.0.6 from
  source: their `_rust.abi3.so` needs `libc.musl-armhf.so.1` (arm/v6,
  Tag_CPU_arch v6KZ) and `libc.musl-armv7.so.1` (arm/v7, v7). So building it
  from source under QEMU worked in the project's CI, with the Rust and OpenSSL
  packages the Dockerfile already installs.
- PyPI has no musl ARM wheel for cryptography 48.0.1 (only `manylinux`
  armv7l, which pip does not install on musl), so without piwheels pip builds
  it from source on arm/v6 and arm/v7. On amd64 it has
  `musllinux_1_2_x86_64` wheels.
- On arm/v7, `TARGETVARIANT` is `v7`, so lxml and charset-normalizer still come
  from their `musllinux_1_2_armv7l` wheels, which are right for ARMv7.
- The image has busybox `wget` (`/usr/bin/wget`, in 1.21's image). `/` is
  `serve_index`, which renders the default specification; `ALLOWED_HOSTS` is
  empty by default.
- The harness's new linkage check (`needed()`, DT_NEEDED from the ELF dynamic
  section) was checked on 1.21's saved image before this was written: of 137
  ELF files in its layers it flags only cryptography's `_rust.abi3.so`
  (`libc.so.6`, `ld-linux-armhf.so.3`), matching `readelf -d`.

## 2. The change (G), saved as `lab/owc/fix-1.22.patch`

1.21's change, plus: remove `# make pip also use piwheels` and `COPY
docker/pip.conf /etc/pip.conf` from the `Dockerfile`, and delete
`docker/pip.conf`.

## 3. Builds

From a fresh clone at the commit above, `docker buildx build --no-cache
--load`, the local `default` builder: **GX** `linux/amd64` (native; a check
that the tests themselves work), **G6** `linux/arm/v6` and **G7**
`linux/arm/v7` under QEMU's default CPU, as the project's CI builds them. G6
and G7 may build at the same time; limit 8 hours each.

## 4. Tests and expected results (written before any run)

Static (`owcfix.py`, on `docker export` of each image):

| | Check | GX | G6 | G7 |
|---|---|---|---|---|
| B | build exit code | 0 | 0 | 0 |
| P | the string "piwheels" in the build log | 0 | 0 | 0 |
| W | installed packages with a platform wheel not built from source in this build | (not predicted) | none | lxml and charset-normalizer only, both `musllinux_1_2_armv7l` |
| L | ELF files that need a glibc library (`libc.so.6`, `ld-linux*`, ...) | none | none | none |
| A | the scanner's verdicts | (not judged) | no `incompatible`; `mixed` only musl's loader | (not judged) |

Runs (run.docker_run's settings, `--network none`, `--platform` as built):

| | Test | Limit |
|---|---|---|
| H | `/bin/sh -c`: the image's `start-service.sh` with `WORKERS=1` in the background, then `wget http://127.0.0.1:80/` every 2 s until it gets a non-empty page; prints `ok` | 600 s |
| T2 | 1.21's T2 (charset-normalizer and the 7 lxml modules imported, `<a>x</a>` printed) | 120 s |
| T3 | `python3 -c "import open_web_calendar.app"` | 300 s |

| Build | Platforms | Repeats | Expected |
|---|---|---|---|
| GX | workstation, native | 1 | H `ok`, T2 `<a>x</a>`, T3 exit 0 |
| G6 | P2 (QEMU arm1176), P4 (Zero W) | 5 | the same, 5 of 5 each, no CPU fault |
| G7 | P1 (QEMU default CPU), P3 (Zero 2 W, 32-bit userland) | 5 | the same, 5 of 5 each |

**Order and stop rule:** GX is built and run first. If any GX test fails, the
run stops there and the failure is reported before any arm build (the test,
not the fix, would be in doubt). Then G6 and G7 are built; static checks; G6 on
P2 then P4; G7 on P1 then P3. Each image is loaded on a board with `docker
load` and removed after (from the workstation too) unless it was there before.

**What the result would show:** that the pull request's change, built as the
project's CI builds it, gives arm/v6 and arm/v7 images that start and serve
the calendar's page on real hardware, with no ARMv7 code in the arm/v6 image
and no glibc-linked code in either.

## 5. Limits

- One request to `/`; the calendar's features (fetching calendars) need the
  network, which the runs do not have.
- The `default` builder (docker driver), not CI's `docker-container` builder;
  QEMU 8.2.2 from the host, as in 1.21.
- amd64 is checked to validate the tests, not as a claim about the amd64
  image; arm64 and 386 are not built. (piwheels has no wheels for them, so
  removing it should not change what pip installs there, but this is not
  tested.)
- Building cryptography's Rust code under emulation is slow; CI time for the
  arm images goes up the same way (the published images also built it from
  source; their CI times were not checked).

## 6. Order

Commit this proposal and the harness change; get approval; GX; G6 and G7; as
in section 4; cleanup; notebook; results; draft the pull request.
